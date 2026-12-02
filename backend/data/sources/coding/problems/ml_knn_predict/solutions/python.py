def knn_predict(train_points, train_labels, queries, k):
    out = []
    for q in queries:
        dist = sorted((sum((a - b) ** 2 for a, b in zip(p, q)), i) for i, p in enumerate(train_points))
        stats = {}
        for d, i in dist[:k]:
            c, s = stats.get(train_labels[i], (0, 0.0))
            stats[train_labels[i]] = (c + 1, s + d)
        out.append(min(stats, key=lambda lab: (-stats[lab][0], stats[lab][1], lab)))
    return out
