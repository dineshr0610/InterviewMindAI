import math

def ks_drift(reference, current, alpha):
    n, m = len(reference), len(current)
    if n == 0 or m == 0:
        return [0.0, 0.0, 0.0]
    a, b = sorted(reference), sorted(current)
    i = j = 0
    d = 0.0
    while i < n or j < m:
        x = min(a[i] if i < n else math.inf, b[j] if j < m else math.inf)
        while i < n and a[i] == x:
            i += 1
        while j < m and b[j] == x:
            j += 1
        d = max(d, abs(i / n - j / m))
    crit = math.sqrt(-math.log(alpha / 2) / 2) * math.sqrt((n + m) / (n * m))
    return [d, crit, 1.0 if d > crit else 0.0]
