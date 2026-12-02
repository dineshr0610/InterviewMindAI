import math

def iqr_outliers(values):
    s = sorted(values)
    n = len(s)

    def quantile(q):
        pos = (n - 1) * q
        lo = math.floor(pos)
        if lo + 1 >= n:
            return s[lo]
        return s[lo] + (s[lo + 1] - s[lo]) * (pos - lo)

    q1, q3 = quantile(0.25), quantile(0.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return [i for i, v in enumerate(values) if v < low or v > high]
