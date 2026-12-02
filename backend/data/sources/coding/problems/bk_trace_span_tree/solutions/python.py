def trace_summary(spans):
    by_id = {s[0]: s for s in spans}
    kids = {}
    roots = []
    for s in spans:
        if s[1] == "" or s[1] not in by_id:
            roots.append(s)
        else:
            kids.setdefault(s[1], []).append(s)
    order = lambda s: (int(s[4]), s[0].encode())
    for v in kids.values():
        v.sort(key=order)
    roots.sort(key=order)

    def self_time(s):
        a, b = int(s[4]), int(s[5])
        iv = sorted((max(a, int(c[4])), min(b, int(c[5]))) for c in kids.get(s[0], []))
        covered, cur_s, cur_e = 0, None, None
        for x, y in iv:
            if x >= y:
                continue
            if cur_e is None or x > cur_e:
                if cur_e is not None:
                    covered += cur_e - cur_s
                cur_s, cur_e = x, y
            else:
                cur_e = max(cur_e, y)
        if cur_e is not None:
            covered += cur_e - cur_s
        return (b - a) - covered

    out = []
    seen = set()
    stack = [(r, 0) for r in reversed(roots)]
    while stack:
        s, depth = stack.pop()
        seen.add(s[0])
        dur = int(s[5]) - int(s[4])
        tag = " (orphan)" if depth == 0 and s[1] != "" else ""
        out.append("%s%s.%s %dms self=%dms%s" % ("  " * depth, s[2], s[3], dur, self_time(s), tag))
        for c in reversed(kids.get(s[0], [])):
            stack.append((c, depth + 1))
    if roots:
        root = min(roots, key=lambda s: (-(int(s[5]) - int(s[4])), int(s[4]), s[0].encode()))
        path = [root]
        while kids.get(path[-1][0]):
            path.append(min(kids[path[-1][0]], key=lambda c: (-int(c[5]), -(int(c[5]) - int(c[4])), c[0].encode())))
        out.append("critical: " + " > ".join("%s.%s" % (s[2], s[3]) for s in path))
    else:
        out.append("critical: -")
    lost = sorted((s[0] for s in spans if s[0] not in seen), key=lambda x: x.encode())
    if lost:
        out.append("unreachable: " + ",".join(lost))
    return out
