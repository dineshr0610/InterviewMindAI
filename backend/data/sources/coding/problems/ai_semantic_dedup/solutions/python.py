import math


def dedup_representatives(embeddings, threshold):
    units = []
    for v in embeddings:
        n = math.sqrt(sum(x * x for x in v))
        units.append([x / n for x in v] if n > 0 else None)
    kept = []
    rep = []
    for i, u in enumerate(units):
        best, best_sim = -1, None
        if u is not None:
            for j in kept:
                if units[j] is None:
                    continue
                s = sum(a * b for a, b in zip(u, units[j]))
                if best_sim is None or s > best_sim:
                    best, best_sim = j, s
        if best_sim is not None and best_sim >= threshold:
            rep.append(best)
        else:
            kept.append(i)
            rep.append(i)
    return rep
