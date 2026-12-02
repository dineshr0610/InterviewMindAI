def _assign(points, centroids):
    labels = []
    for p in points:
        best, best_d = 0, None
        for c, cen in enumerate(centroids):
            d = sum((a - b) ** 2 for a, b in zip(p, cen))
            if best_d is None or d < best_d:
                best, best_d = c, d
        labels.append(best)
    return labels

def _update(points, labels, centroids):
    out = []
    for c, cen in enumerate(centroids):
        members = [p for p, lab in zip(points, labels) if lab == c]
        if not members:
            out.append(list(cen))
        else:
            out.append([sum(col) / len(members) for col in zip(*members)])
    return out

def kmeans_fit(points, init_centroids, max_iter):
    centroids = [list(c) for c in init_centroids]
    labels = _assign(points, centroids)
    iterations = 0
    while iterations < max_iter:
        centroids = _update(points, labels, centroids)
        iterations += 1
        new_labels = _assign(points, centroids)
        stop = new_labels == labels
        labels = new_labels
        if stop:
            break
    inertia = sum(sum((a - b) ** 2 for a, b in zip(p, centroids[lab])) for p, lab in zip(points, labels))
    return {"centroids": centroids, "labels": labels, "iterations": iterations, "inertia": float(inertia)}
