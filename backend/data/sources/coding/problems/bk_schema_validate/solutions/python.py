import json


def _jtype(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    return "object"


def _check(schema, value, path, errs):
    t = _jtype(value)
    want = schema.get("type")
    if want is not None:
        if want == "integer":
            ok = t == "number" and float(value).is_integer()
        else:
            ok = want == t
        if not ok:
            errs.append(path + ": type")
            return
    if "enum" in schema:
        if not any(_jtype(e) == t and e == value for e in schema["enum"]):
            errs.append(path + ": enum")
    if t == "object":
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                errs.append(path + "." + name + ": required")
        if schema.get("additionalProperties") is False:
            for name in sorted(value):
                if name not in props:
                    errs.append(path + "." + name + ": additionalProperties")
        for name in sorted(value):
            if name in props:
                _check(props[name], value[name], path + "." + name, errs)
    elif t == "array":
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(path + ": minItems")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(path + ": maxItems")
        if "items" in schema:
            for i, item in enumerate(value):
                _check(schema["items"], item, "%s[%d]" % (path, i), errs)
    elif t == "string":
        if "minLength" in schema and len(value) < schema["minLength"]:
            errs.append(path + ": minLength")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errs.append(path + ": maxLength")
    elif t == "number":
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(path + ": minimum")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(path + ": maximum")


def validate_payloads(schema, payloads):
    sch = json.loads(schema)
    out = []
    for p in payloads:
        try:
            value = json.loads(p)
        except ValueError:
            out.append("invalid json")
            continue
        errs = []
        _check(sch, value, "$", errs)
        out.append("; ".join(errs) if errs else "ok")
    return out
