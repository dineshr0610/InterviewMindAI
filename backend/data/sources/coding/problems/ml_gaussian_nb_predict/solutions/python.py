import math

def _var(values):
    m = sum(values) / len(values)
    return sum((v - m) ** 2 for v in values) / len(values), m

def gaussian_nb_predict(train_points, train_labels, queries):
    n, d = len(train_points), len(train_points[0])
    big = max(_var([row[j] for row in train_points])[0] for j in range(d))
    eps = 1e-9 * big if big > 0 else 1e-9
    model = {}
    for c in sorted(set(train_labels)):
        rows = [p for p, lab in zip(train_points, train_labels) if lab == c]
        stats = [_var([r[j] for r in rows]) for j in range(d)]
        model[c] = (math.log(len(rows) / n), [(m, v + eps) for v, m in stats])
    out = []
    for x in queries:
        best, best_score = None, None
        for c, (prior, stats) in model.items():
            score = prior
            for xj, (m, v) in zip(x, stats):
                score += -0.5 * math.log(2 * math.pi * v) - (xj - m) ** 2 / (2 * v)
            if best_score is None or score > best_score:
                best, best_score = c, score
        out.append(best)
    return out
