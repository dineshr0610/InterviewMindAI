import re

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def render_template(template, names, values):
    env = dict(zip(names, values))
    out, missing = [], []
    i, n = 0, len(template)
    while i < n:
        if template.startswith("\\{{", i):
            out.append("{{")
            i += 3
            continue
        if template.startswith("{{", i):
            close = template.find("}}", i + 2)
            if close != -1:
                inner = template[i + 2:close]
                has_default = "|" in inner
                name, _, default = inner.partition("|")
                name, default = name.strip(" "), default.strip(" ")
                if _NAME.match(name):
                    if name in env:
                        out.append(env[name])
                    elif has_default:
                        out.append(default)
                    elif name not in missing:
                        missing.append(name)
                    i = close + 2
                    continue
            out.append("{")
            i += 1
            continue
        out.append(template[i])
        i += 1
    if missing:
        return "ERROR: missing variables: " + ", ".join(missing)
    return "".join(out)
