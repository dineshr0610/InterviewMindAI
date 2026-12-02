def _median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def mad_anomalies(values, window, threshold):
    flagged = []
    for i in range(window, len(values)):
        hist = values[i - window:i]
        med = _median(hist)
        mad = _median([abs(x - med) for x in hist])
        if mad == 0:
            if values[i] != med:
                flagged.append(i)
        elif abs(0.6745 * (values[i] - med) / mad) > threshold:
            flagged.append(i)
    return flagged
