import re
import sys

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
text = sys.stdin.read()
lines = text.split("\n")
if lines and lines[-1] == "":
    lines.pop()
values = {}
i = 0
while i < len(lines) and lines[i] != "---":
    line = lines[i]
    i += 1
    s = line.strip()
    if not s or s.startswith("#"):
        continue
    eq = line.find("=")
    if eq > 0 and NAME.fullmatch(line[:eq]):
        values[line[:eq]] = line[eq + 1:]
template = lines[i + 1:]
undefined = set()


def render(s):
    out = []
    pos = 0
    while True:
        p = s.find("$", pos)
        if p < 0:
            out.append(s[pos:])
            return "".join(out)
        out.append(s[pos:p])
        nxt = s[p + 1:p + 2]
        if nxt == "$":
            out.append("$")
            pos = p + 2
        elif nxt == "{":
            close = s.find("}", p + 2)
            if close < 0:
                out.append(s[p:])
                return "".join(out)
            expr = s[p + 2:close]
            pos = close + 1
            m = NAME.match(expr)
            if not m:
                out.append("${" + expr + "}")
                continue
            name, tail = m.group(0), expr[m.end():]
            if tail == "":
                if name in values:
                    out.append(values[name])
                else:
                    undefined.add(name)
            elif tail.startswith(":-"):
                v = values.get(name, "")
                out.append(v if v != "" else tail[2:])
            elif tail.startswith("-"):
                out.append(values[name] if name in values else tail[1:])
            else:
                out.append("${" + expr + "}")
        else:
            out.append("$")
            pos = p + 1


rendered = [render(t) for t in template]
if undefined:
    print("ERROR: undefined variable(s): " + ", ".join(sorted(undefined)))
else:
    for r in rendered:
        print(r)
