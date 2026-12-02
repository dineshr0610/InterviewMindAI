import bisect

def quantile_bin(train, test, n_bins):
    s = sorted(train)
    n = len(s)
    edges = []
    for k in range(n_bins + 1):
        lo, rem = divmod((n - 1) * k, n_bins)
        e = s[lo] if rem == 0 else s[lo] + (s[lo + 1] - s[lo]) * (rem / n_bins)
        if not edges or e != edges[-1]:
            edges.append(e)
    interior = edges[1:-1]
    return [bisect.bisect_right(interior, x) for x in test]
