import math


def most_similar(query, documents):
    def norm(v):
        return math.sqrt(sum(x * x for x in v))

    qn = norm(query)
    best_index, best_score = -1, -2.0
    for i, doc in enumerate(documents):
        dn = norm(doc)
        if qn == 0 or dn == 0:
            continue
        score = sum(a * b for a, b in zip(query, doc)) / (qn * dn)
        if score > best_score + 1e-9:      # within 1e-9 counts as a tie: the earlier index stays
            best_index, best_score = i, score
    return best_index
