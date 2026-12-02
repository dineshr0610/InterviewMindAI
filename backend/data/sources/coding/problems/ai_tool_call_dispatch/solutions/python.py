import json


def _type_ok(value, t):
    if t == "string":
        return isinstance(value, str)
    if t == "boolean":
        return isinstance(value, bool)
    if t == "null":
        return value is None
    if t == "array":
        return isinstance(value, list)
    if t == "object":
        return isinstance(value, dict)
    if isinstance(value, bool):
        return False
    if t == "integer":
        return isinstance(value, int)
    return isinstance(value, (int, float))


def _arguments_ok(args, decl):
    props = decl.get("properties", {})
    for name in decl.get("required", []):
        if name not in args:
            return False
    for name, value in args.items():
        if name in props:
            if not _type_ok(value, props[name].get("type")):
                return False
        elif not decl.get("additionalProperties", False):
            return False
    return True


def dispatch_tool_calls(model_output, registry):
    try:
        payload = json.loads(model_output)
    except ValueError:
        payload = None
    if not isinstance(payload, dict) or not isinstance(payload.get("tool_calls"), list):
        return [{"id": None, "status": "error", "error": "malformed_output"}]
    results, seen = [], set()

    def fail(call_id, code):
        results.append({"id": call_id, "status": "error", "error": code})

    for call in payload["tool_calls"]:
        if not isinstance(call, dict) or not isinstance(call.get("id"), str) or not isinstance(call.get("name"), str):
            fail(None, "malformed_call")
            continue
        call_id, name = call["id"], call["name"]
        if call_id in seen:
            fail(call_id, "duplicate_id")
            continue
        seen.add(call_id)
        tool = registry.get(name)
        if tool is None:
            fail(call_id, "unknown_tool")
            continue
        args = call.get("arguments", {})
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = None
        if not isinstance(args, dict):
            fail(call_id, "invalid_arguments")
            continue
        if not _arguments_ok(args, tool["parameters"]):
            fail(call_id, "bad_arguments")
            continue
        try:
            value = tool["function"](**args)
        except Exception as exc:
            fail(call_id, "tool_error:" + type(exc).__name__)
            continue
        try:
            json.dumps(value)
        except (TypeError, ValueError):
            fail(call_id, "unserializable_result")
            continue
        results.append({"id": call_id, "status": "ok", "result": value})
    return results
