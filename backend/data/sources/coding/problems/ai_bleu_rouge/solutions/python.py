import math
from collections import Counter


def _grams(toks, n):
    return Counter(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1))


def _lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def bleu_rouge(candidate, references):
    cand = candidate.lower().split()
    refs = [r.lower().split() for r in references]
    c = len(cand)
    if c == 0:
        return [0.0, 0.0]
    logs, m1 = 0.0, 0
    for n in range(1, 5):
        cg = _grams(cand, n)
        best = Counter()
        for r in refs:
            for g, k in _grams(r, n).items():
                best[g] = max(best[g], k)
        m = sum(min(k, best[g]) for g, k in cg.items())
        t = max(c - n + 1, 0)
        if n == 1:
            m1 = m
            if m == 0:
                break
            logs += math.log(m / t)
        else:
            logs += math.log((m + 1) / (t + 1))
    bleu = 0.0
    if m1 > 0:
        r = min((len(x) for x in refs), key=lambda L: (abs(L - c), L))
        bp = 1.0 if c > r else math.exp(1 - r / c)
        bleu = bp * math.exp(logs / 4)
    rouge = 0.0
    for r in refs:
        L = _lcs(cand, r)
        if L:
            p, rc = L / c, L / len(r)
            rouge = max(rouge, 2 * p * rc / (p + rc))
    return [bleu, rouge]
