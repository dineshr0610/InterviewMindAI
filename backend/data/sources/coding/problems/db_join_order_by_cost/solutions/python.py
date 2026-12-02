def best_join_order(tables, rows, predicates):
    n = len(tables)
    idx = {t: i for i, t in enumerate(tables)}
    preds = []
    adj = [0] * n
    for p in predicates:
        a, b, d = p.split()
        i, j = idx[a], idx[b]
        preds.append((i, j, int(d)))
        adj[i] |= 1 << j
        adj[j] |= 1 << i
    full = (1 << n) - 1
    size = [0.0] * (full + 1)
    for s in range(1, full + 1):
        v = 1.0
        for i in range(n):
            if s >> i & 1:
                v *= rows[i]
        for i, j, d in preds:
            if s >> i & 1 and s >> j & 1:
                v /= d
        size[s] = v

    def better(c1, o1, c2, o2):
        if o2 is None:
            return True
        tol = 1e-9 * max(1.0, abs(c1), abs(c2))
        if abs(c1 - c2) > tol:
            return c1 < c2
        return o1 < o2

    best = [None] * (full + 1)
    for i in range(n):
        best[1 << i] = (0.0, [tables[i]])
    for s in sorted(range(1, full + 1), key=lambda x: bin(x).count("1")):
        if best[s] is None or s == full:
            continue
        cost, order = best[s]
        for j in range(n):
            if s >> j & 1 or not adj[j] & s:
                continue
            t = s | 1 << j
            c = cost + size[t]
            o = order + [tables[j]]
            if best[t] is None or better(c, o, best[t][0], best[t][1]):
                best[t] = (c, o)
    return best[full][1]
