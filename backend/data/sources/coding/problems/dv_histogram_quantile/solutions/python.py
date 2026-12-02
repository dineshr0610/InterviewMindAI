import math


def histogram_quantiles(start, end, quantiles):
    def parse(le):
        return math.inf if le == "+Inf" else float(le)

    before = {parse(le): c for le, c in start}
    buckets = []
    for le, c in end:
        b = parse(le)
        prev = before.get(b, 0)
        buckets.append((b, c - prev if c >= prev else c))  # a counter reset restarts from 0
    buckets.sort()
    for i in range(1, len(buckets)):
        if buckets[i][1] < buckets[i - 1][1]:
            buckets[i] = (buckets[i][0], buckets[i - 1][1])
    out = []
    for q in quantiles:
        if len(buckets) < 2 or buckets[-1][0] != math.inf or buckets[-1][1] == 0:
            out.append(None)
            continue
        total = buckets[-1][1]
        rank = q * total
        i = next(k for k, (_, c) in enumerate(buckets) if c >= rank)
        if i == len(buckets) - 1:
            out.append(buckets[-2][0])
            continue
        upper, count = buckets[i]
        if i == 0:
            if upper <= 0:
                out.append(upper)
                continue
            lower, below = 0.0, 0
        else:
            lower, below = buckets[i - 1]
        out.append(lower + (upper - lower) * (rank - below) / (count - below))
    return out
