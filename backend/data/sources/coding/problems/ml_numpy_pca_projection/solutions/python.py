import numpy as np

def pca_transform(train, test, n_components):
    X = np.asarray(train, dtype=float)
    mu = X.mean(axis=0)
    Xc = X - mu
    cov = Xc.T @ Xc / (X.shape[0] - 1)
    vals, vecs = np.linalg.eigh(cov)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    comps = vecs[:, :n_components].T.copy()
    for row in comps:
        if row[np.argmax(np.abs(row))] < 0:
            row *= -1
    ratio = vals[:n_components] / vals.sum()
    T = np.asarray(test, dtype=float).reshape(-1, X.shape[1])
    proj = (T - mu) @ comps.T
    return {"components": comps.tolist(), "explained_variance_ratio": ratio.tolist(), "projected": proj.tolist()}
