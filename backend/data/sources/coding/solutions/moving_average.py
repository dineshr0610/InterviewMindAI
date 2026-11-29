def moving_average(values, k):
    if k <= 0 or k > len(values):
        return []
    window = sum(values[:k])
    out = [round(window / k, 2)]
    for i in range(k, len(values)):
        window += values[i] - values[i - k]
        out.append(round(window / k, 2))
    return out
