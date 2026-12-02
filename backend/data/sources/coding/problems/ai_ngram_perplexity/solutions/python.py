import math
from collections import Counter


def bigram_perplexity(train, test, k):
    seen = set()
    big, hist = Counter(), Counter()
    for s in train:
        toks = s.lower().split()
        seen.update(toks)
        wrapped = ["<s>"] + toks + ["</s>"]
        for a, b in zip(wrapped, wrapped[1:]):
            big[(a, b)] += 1
            hist[a] += 1
    v = len(seen) + 2
    total, n = 0.0, 0
    for s in test:
        toks = [t if t in seen else "<unk>" for t in s.lower().split()]
        wrapped = ["<s>"] + toks + ["</s>"]
        for a, b in zip(wrapped, wrapped[1:]):
            total += math.log((big[(a, b)] + k) / (hist[a] + k * v))
            n += 1
    return math.exp(-total / n)
