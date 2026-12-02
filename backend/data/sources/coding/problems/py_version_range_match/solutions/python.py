import re

_NUM = re.compile(r"[0-9]+(\.[0-9]+){0,2}")


def _parse(text, full=False):
    text = text.strip()
    if not _NUM.fullmatch(text):
        raise ValueError(text)
    parts = [int(p) for p in text.split(".")]
    if full and len(parts) != 3:
        raise ValueError(text)
    return parts


def _pad(parts):
    return tuple(parts + [0] * (3 - len(parts)))


def _clause(clause):
    c = clause.strip()
    if not c:
        raise ValueError("empty clause")
    for op in (">=", "<=", "~=", "==", "!=", ">", "<", "^", "~"):
        if c.startswith(op):
            body = c[len(op):].strip()
            break
    else:
        op, body = "==", c
    if op in ("==", "!=") and body.endswith(".*"):
        prefix = tuple(_parse(body[:-2]))
        if len(prefix) > 2:
            raise ValueError(body)
        inside = lambda v, p=prefix: v[:len(p)] == p
        return inside if op == "==" else (lambda v, f=inside: not f(v))
    if op == "~=":
        parts = _parse(body)
        if len(parts) == 1:
            raise ValueError(body)
        low = _pad(parts)
        fixed = tuple(parts[:-1])
        return lambda v, lo=low, fx=fixed: v >= lo and v[:len(fx)] == fx
    if op == "^":
        x, y, z = _parse(body, full=True)
        hi = (x + 1, 0, 0) if x > 0 else ((0, y + 1, 0) if y > 0 else (0, 0, z + 1))
        return lambda v, lo=(x, y, z), hi=hi: lo <= v < hi
    if op == "~":
        x, y, z = _parse(body, full=True)
        return lambda v, lo=(x, y, z), hi=(x, y + 1, 0): lo <= v < hi
    target = _pad(_parse(body))
    return {
        ">=": lambda v: v >= target, "<=": lambda v: v <= target, ">": lambda v: v > target,
        "<": lambda v: v < target, "==": lambda v: v == target, "!=": lambda v: v != target,
    }[op]


def matching_versions(versions, spec):
    try:
        alternatives = [[_clause(c) for c in alt.split(",")] for alt in spec.split("||")]
    except ValueError:
        return ["invalid"]
    keyed = sorted((tuple(int(p) for p in v.split(".")), v) for v in versions)
    return [v for key, v in keyed if any(all(c(key) for c in alt) for alt in alternatives)]
