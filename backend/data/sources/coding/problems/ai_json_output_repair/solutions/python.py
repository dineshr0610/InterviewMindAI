import json


def _bad_constant(name):
    raise ValueError(name)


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
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return t == "number" or float(value).is_integer()


def repair_json_output(raw, required, types):
    text = raw
    fence = text.find("```")
    if fence != -1:
        nl = text.find("\n", fence)
        text = "" if nl == -1 else text[nl + 1:]
        end = text.find("```")
        if end != -1:
            text = text[:end]
    start = text.find("{")
    stop = text.rfind("}")
    if start == -1 or stop < start:
        return {"error": "no_object"}
    text = text[start:stop + 1]
    out = []
    in_str = esc = False
    for i, ch in enumerate(text):
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == ",":
            j = i + 1
            while j < len(text) and text[j] in " \t\r\n":
                j += 1
            if j < len(text) and text[j] in "}]":
                continue
        out.append(ch)
    try:
        obj = json.loads("".join(out), parse_constant=_bad_constant)
    except ValueError:
        return {"error": "parse_error"}
    if not isinstance(obj, dict):
        return {"error": "parse_error"}
    for key, t in zip(required, types):
        if key not in obj:
            return {"error": "missing:" + key}
        if not _type_ok(obj[key], t):
            return {"error": "type:" + key}
    return {key: obj[key] for key in required}
