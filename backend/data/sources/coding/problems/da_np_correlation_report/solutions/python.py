import numpy as np


def correlation_report(matrix):
    x = np.asarray(matrix, dtype=float)
    k = x.shape[1]
    centered = x - x.mean(axis=0)
    norms = np.sqrt((centered ** 2).sum(axis=0))
    safe = np.where(norms == 0, 1.0, norms)
    corr = (centered.T @ centered) / np.outer(safe, safe)
    corr[norms == 0, :] = 0.0
    corr[:, norms == 0] = 0.0
    np.fill_diagonal(corr, 1.0)
    corr = np.round(corr, 6)
    best, best_val = [], -1.0
    for i in range(k):
        for j in range(i + 1, k):
            if abs(corr[i, j]) > best_val:
                best, best_val = [i, j], abs(corr[i, j])
    return {"matrix": corr.tolist(), "strongest_pair": best}
