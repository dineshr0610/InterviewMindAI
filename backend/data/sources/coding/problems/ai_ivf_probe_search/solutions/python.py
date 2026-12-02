def ivf_search(centroids, docs, query, nprobe, k):
    def d2(a, b):
        return sum((x - y) * (x - y) for x, y in zip(a, b))

    buckets = [[] for _ in centroids]
    for i, doc in enumerate(docs):
        best, best_d = 0, None
        for c, cen in enumerate(centroids):
            dist = d2(doc, cen)
            if best_d is None or dist < best_d:
                best, best_d = c, dist
        buckets[best].append(i)
    order = sorted(range(len(centroids)), key=lambda c: (d2(query, centroids[c]), c))
    cands = [i for c in order[:nprobe] for i in buckets[c]]
    cands.sort(key=lambda i: (d2(query, docs[i]), i))
    return cands[:k]
