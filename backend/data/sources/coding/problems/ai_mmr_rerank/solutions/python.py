import math


def mmr_select(query, docs, k, lambda_):
    def unit(v):
        n = math.sqrt(sum(x * x for x in v))
        return [x / n for x in v] if n > 0 else [0.0] * len(v)

    q = unit(query)
    units = [unit(d) for d in docs]
    rel = [sum(a * b for a, b in zip(q, u)) for u in units]
    red = [0.0] * len(docs)
    chosen = []
    taken = [False] * len(docs)
    while len(chosen) < min(k, len(docs)):
        best, best_score = -1, None
        for i in range(len(docs)):
            if taken[i]:
                continue
            score = lambda_ * rel[i] - (1 - lambda_) * red[i]
            if best_score is None or score > best_score:
                best, best_score = i, score
        chosen.append(best)
        taken[best] = True
        for i in range(len(docs)):
            if not taken[i]:
                s = sum(a * b for a, b in zip(units[i], units[best]))
                if len(chosen) == 1 or s > red[i]:
                    red[i] = s
    return chosen
