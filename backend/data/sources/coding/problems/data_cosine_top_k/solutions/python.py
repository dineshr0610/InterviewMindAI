import math
from functools import cmp_to_key

TIE_EPS = 1e-9


def cosine_top_k(query, docs, k):
    qn = math.sqrt(sum(v * v for v in query))
    sims = []
    for doc in docs:
        dn = math.sqrt(sum(v * v for v in doc))
        dot = sum(a * b for a, b in zip(query, doc))
        sims.append(dot / (qn * dn) if qn > 0 and dn > 0 else 0.0)

    def better(i, j):
        if abs(sims[i] - sims[j]) <= TIE_EPS:     # equal within the tolerance: smaller index first
            return i - j
        return -1 if sims[i] > sims[j] else 1

    order = sorted(range(len(docs)), key=cmp_to_key(better))
    return order[:k]
