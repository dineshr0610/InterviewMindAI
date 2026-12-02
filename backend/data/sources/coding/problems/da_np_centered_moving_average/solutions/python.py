import numpy as np


def centered_moving_average(values, half_window):
    x = np.asarray(values, dtype=float)
    n = x.size
    if n == 0:
        return []
    csum = np.concatenate(([0.0], np.cumsum(x)))
    idx = np.arange(n)
    lo = np.maximum(idx - half_window, 0)
    hi = np.minimum(idx + half_window, n - 1) + 1
    means = (csum[hi] - csum[lo]) / (hi - lo)
    return np.round(means, 4).tolist()
