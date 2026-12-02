import re

_REQ = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*==\s*([0-9]+(?:\.[0-9]+)*)(?=\s|;|$)")


def _parse(text):
    pins = {}
    logical, buffer = [], ""
    for raw in text.split("\n"):
        if raw.rstrip().endswith("\\"):
            buffer += raw.rstrip()[:-1] + " "
            continue
        logical.append(buffer + raw)
        buffer = ""
    if buffer:
        logical.append(buffer)
    for line in logical:
        line = re.sub(r"(^|\s)#.*", "", line).strip()
        if not line or line.startswith("-"):
            continue
        m = _REQ.match(line)
        if m:
            name = re.sub(r"[-_.]+", "-", m.group(1)).lower()
            pins[name] = m.group(3)
    return pins


def _key(version):
    return [int(p) for p in version.split(".")]


def _cmp(a, b):
    x, y = _key(a), _key(b)
    n = max(len(x), len(y))
    x += [0] * (n - len(x))
    y += [0] * (n - len(y))
    return (x > y) - (x < y)


def diff_locks(old_text, new_text):
    old, new = _parse(old_text), _parse(new_text)
    out = []
    for name in sorted(set(old) | set(new)):
        if name not in old:
            out.append(f"added {name} {new[name]}")
        elif name not in new:
            out.append(f"removed {name} {old[name]}")
        else:
            c = _cmp(new[name], old[name])
            if c > 0:
                out.append(f"upgraded {name} {old[name]} -> {new[name]}")
            elif c < 0:
                out.append(f"downgraded {name} {old[name]} -> {new[name]}")
    return out
