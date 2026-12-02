def best_gini_split(features, labels):
    n, d = len(features), len(features[0])
    total = {}
    for y in labels:
        total[y] = total.get(y, 0) + 1
    parent = 1.0 - sum(c * c for c in total.values()) / (n * n)
    best = None
    for j in range(d):
        order = sorted(range(n), key=lambda i: features[i][j])
        left = {}
        right = dict(total)
        sl = 0
        sr = sum(c * c for c in right.values())
        for pos in range(n - 1):
            i = order[pos]
            y = labels[i]
            sl += 2 * left.get(y, 0) + 1
            left[y] = left.get(y, 0) + 1
            sr -= 2 * right[y] - 1
            right[y] -= 1
            a, b = features[i][j], features[order[pos + 1]][j]
            if a == b:
                continue
            nl, nr = pos + 1, n - pos - 1
            imp = 1.0 - (sl / nl + sr / nr) / n
            t = (a + b) / 2
            if best is None or imp < best[2] - 1e-9:
                best = [j, t, imp]
    return best if best is not None else [-1, 0.0, parent]
