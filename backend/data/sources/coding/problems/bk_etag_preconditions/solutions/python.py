import re

_TAG = re.compile(r'(W/)?"([^"]*)"$')


def _tags(value):
    if value.strip() == "*":
        return "*"
    out = []
    for part in value.split(","):
        m = _TAG.match(part.strip(" "))
        if m:
            out.append((m.group(1) is not None, '"' + m.group(2) + '"'))
    return out


def handle_conditional(requests):
    store = {}
    counter = 0
    out = []
    for method, path, if_match, if_none, body in requests:
        cur = store.get(path)
        if if_match:
            tags = _tags(if_match)
            ok = cur is not None and (tags == "*" or any(not weak and t == cur[0] for weak, t in tags))
            if not ok:
                out.append("412")
                continue
        if if_none:
            tags = _tags(if_none)
            hit = cur is not None and (tags == "*" or any(t == cur[0] for _w, t in tags))
            if hit:
                out.append("304 " + cur[0] if method == "GET" else "412")
                continue
        if method == "GET":
            out.append("404" if cur is None else "200 %s %s" % cur)
        elif method == "PUT":
            if cur is not None and not if_match and not if_none:
                out.append("428")
                continue
            counter += 1
            store[path] = ('"%d"' % counter, body)
            out.append(("201 " if cur is None else "200 ") + store[path][0])
        else:
            if cur is None:
                out.append("404")
            elif not if_match:
                out.append("428")
            else:
                del store[path]
                out.append("204")
    return out
