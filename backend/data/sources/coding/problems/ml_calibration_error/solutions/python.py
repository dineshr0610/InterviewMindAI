import math

def calibration_error(probabilities, labels, n_bins):
    n = len(probabilities)
    if n == 0:
        return [0.0, 0.0]
    cnt = [0] * n_bins
    psum = [0.0] * n_bins
    pos = [0] * n_bins
    for p, y in zip(probabilities, labels):
        b = min(math.floor(p * n_bins), n_bins - 1)
        cnt[b] += 1
        psum[b] += p
        pos[b] += y
    ece = mce = 0.0
    for b in range(n_bins):
        if cnt[b]:
            gap = abs(pos[b] / cnt[b] - psum[b] / cnt[b])
            ece += cnt[b] / n * gap
            mce = max(mce, gap)
    return [ece, mce]
