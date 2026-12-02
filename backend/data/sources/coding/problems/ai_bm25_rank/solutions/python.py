import math
import re
from collections import Counter


def bm25_rank(docs, query, k1, b, k):
    tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    tfs = [Counter(tok(d)) for d in docs]
    lens = [sum(c.values()) for c in tfs]
    n = len(docs)
    if n == 0:
        return []
    avgdl = sum(lens) / n
    terms = list(dict.fromkeys(tok(query)))
    idf = {}
    for t in terms:
        df = sum(1 for c in tfs if t in c)
        idf[t] = math.log((n - df + 0.5) / (df + 0.5) + 1)
    scored = []
    for i, c in enumerate(tfs):
        s = 0.0
        for t in terms:
            tf = c.get(t, 0)
            if tf > 0:
                s += idf[t] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * lens[i] / avgdl))
        if s > 0:
            scored.append((-s, i))
    scored.sort()
    return [i for _, i in scored[:k]]
