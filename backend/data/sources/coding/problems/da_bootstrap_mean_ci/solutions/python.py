def bootstrap_mean_ci(values, resamples, seed, confidence):
    n = len(values)
    state = seed
    means = []
    for _ in range(resamples):
        total = 0
        for _ in range(n):
            state = (state * 48271) % 2147483647
            total += values[state % n]
        means.append(total / n)
    means.sort()
    tail = (100 - confidence) * resamples // 200
    return [means[tail], means[resamples - 1 - tail]]
