import math

def scale_features(values, method):
    n = len(values)
    if n == 0:
        return []
    if method == "minmax":
        lo, hi = min(values), max(values)
        if hi == lo:
            return [0.0] * n
        return [(v - lo) / (hi - lo) for v in values]
    if min(values) == max(values):          # constant column: decided exactly, not via a float std
        return [0.0] * n
    mean = sum(values) / n
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / n)
    return [(v - mean) / std for v in values]
