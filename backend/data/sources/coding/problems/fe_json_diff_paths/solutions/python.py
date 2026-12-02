def _kind(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    return "object"


def json_diff_paths(left, right):
    out = []

    def walk(a, b, path):
        ka, kb = _kind(a), _kind(b)
        if ka != kb:
            out.append(path)
        elif ka == "object":
            for key in set(a) | set(b):
                child = path + "." + key
                if key not in a or key not in b:
                    out.append(child)
                else:
                    walk(a[key], b[key], child)
        elif ka == "array":
            for i in range(max(len(a), len(b))):
                child = "%s[%d]" % (path, i)
                if i >= len(a) or i >= len(b):
                    out.append(child)
                else:
                    walk(a[i], b[i], child)
        elif a != b:
            out.append(path)

    walk(left, right, "$")
    return sorted(out)
