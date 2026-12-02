import numpy as np

def minibatch_sgd(features, targets, batch_size, learning_rate, epochs, permutations):
    X = np.asarray(features, dtype=float)
    y = np.asarray(targets, dtype=float)
    w = np.zeros(X.shape[1])
    b = 0.0
    for e in range(epochs):
        perm = np.asarray(permutations[e % len(permutations)])
        Xp, yp = X[perm], y[perm]
        for s in range(0, len(perm), batch_size):
            Xb, yb = Xp[s:s + batch_size], yp[s:s + batch_size]
            r = Xb @ w + b - yb
            m = len(yb)
            w = w - learning_rate * (2.0 / m) * (Xb.T @ r)
            b = b - learning_rate * (2.0 / m) * float(r.sum())
    return [float(v) for v in w] + [float(b)]
