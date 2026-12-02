import string
from collections import Counter

_PUNCT = set(string.punctuation)


def _norm(s):
    s = "".join(ch for ch in s.lower() if ch not in _PUNCT)
    return [t for t in s.split() if t not in ("a", "an", "the")]


def _f1(p, g):
    if not p or not g:
        return float(p == g)
    common = sum((Counter(p) & Counter(g)).values())
    if common == 0:
        return 0.0
    pr, rc = common / len(p), common / len(g)
    return 2 * pr * rc / (pr + rc)


def qa_scores(predictions, golds):
    if not predictions:
        return [0.0, 0.0]
    em = f1 = 0.0
    for pred, gs in zip(predictions, golds):
        p = _norm(pred)
        normed = [_norm(g) for g in gs]
        em += max((float(p == g) for g in normed), default=0.0)
        f1 += max((_f1(p, g) for g in normed), default=0.0)
    return [em / len(predictions), f1 / len(predictions)]
