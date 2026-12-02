import re

_Q = re.compile(r"(0(\.\d{0,3})?|1(\.0{0,3})?)$")


def _parse(header):
    ranges = []
    for part in header.split(","):
        pieces = part.split(";")
        mt = pieces[0].strip(" \t").lower()
        if mt.count("/") != 1:
            continue
        t, s = mt.split("/")
        if not t or not s or any(c in mt for c in " \t") or (t == "*" and s != "*"):
            continue
        q = 1000
        ok = True
        for p in pieces[1:]:
            if "=" not in p:
                continue
            k, v = p.split("=", 1)
            if k.strip(" \t").lower() == "q":
                v = v.strip(" \t")
                if not _Q.match(v):
                    ok = False
                    break
                whole, _, frac = v.partition(".")
                q = int(whole) * 1000 + int((frac + "000")[:3])
        if ok:
            ranges.append((t, s, q))
    return ranges or [("*", "*", 1000)]


def negotiate(available, headers):
    out = []
    for h in headers:
        ranges = _parse(h)
        best, best_q = None, 0
        for media in available:
            t, s = media.lower().split("/")
            spec, q = -1, 0
            for rt, rs, rq in ranges:
                if rt == t and rs == s:
                    level = 2
                elif rt == t and rs == "*":
                    level = 1
                elif rt == "*" and rs == "*":
                    level = 0
                else:
                    continue
                if level > spec:
                    spec, q = level, rq
            if q > best_q:
                best, best_q = media, q
        out.append(best if best is not None else "406")
    return out
