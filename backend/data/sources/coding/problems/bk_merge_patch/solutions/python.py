import json


def _merge(target, patch):
    if not isinstance(patch, dict):
        return patch
    result = dict(target) if isinstance(target, dict) else {}
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = _merge(result.get(key), value)
    return result


def apply_requests(resource, requests):
    current = json.loads(resource)
    out = []
    for req in requests:
        method, _, text = req.partition(" ")
        try:
            body = json.loads(text)
        except ValueError:
            out.append("400")
            continue
        candidate = body if method == "PUT" else _merge(current, body)
        if not isinstance(candidate, dict):
            out.append("400")
            continue
        if "id" not in candidate or candidate["id"] != current["id"] or type(candidate["id"]) != type(current["id"]):
            out.append("409")
            continue
        current = candidate
        out.append(json.dumps(current, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return out
