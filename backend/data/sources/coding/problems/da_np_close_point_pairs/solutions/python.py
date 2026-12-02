import numpy as np


def close_pairs(points, radius):
    p = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(p) < 2:
        return []
    diff = p[:, None, :] - p[None, :, :]
    d2 = (diff ** 2).sum(axis=2)
    i, j = np.nonzero(np.triu(d2 <= radius * radius, k=1))
    return np.stack([i, j], axis=1).tolist()
