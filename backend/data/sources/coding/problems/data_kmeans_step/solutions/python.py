def kmeans_step(points, centroids):
    k, d = len(centroids), len(centroids[0])
    sums = [[0.0] * d for _ in range(k)]
    counts = [0] * k
    for p in points:
        best, best_dist = 0, None
        for j, c in enumerate(centroids):
            dist = sum((p[t] - c[t]) ** 2 for t in range(d))
            if best_dist is None or dist < best_dist:
                best, best_dist = j, dist
        counts[best] += 1
        for t in range(d):
            sums[best][t] += p[t]
    return [[s / counts[j] for s in sums[j]] if counts[j] else list(centroids[j]) for j in range(k)]
