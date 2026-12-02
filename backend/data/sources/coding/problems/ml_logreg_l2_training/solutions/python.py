import math

def _sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)

def train_logistic_regression(features, labels, learning_rate, l2, epochs):
    n = len(features)
    d = len(features[0])
    w = [0.0] * d
    b = 0.0
    for _ in range(epochs):
        gw = [0.0] * d
        gb = 0.0
        for x, y in zip(features, labels):
            g = _sigmoid(sum(w[j] * x[j] for j in range(d)) + b) - y
            for j in range(d):
                gw[j] += g * x[j]
            gb += g
        w = [w[j] - learning_rate * (gw[j] / n + l2 * w[j]) for j in range(d)]
        b -= learning_rate * gb / n
    loss = 0.0
    for x, y in zip(features, labels):
        p = _sigmoid(sum(w[j] * x[j] for j in range(d)) + b)
        p = min(max(p, 1e-15), 1 - 1e-15)
        loss -= y * math.log(p) + (1 - y) * math.log(1 - p)
    loss = loss / n + l2 / 2 * sum(v * v for v in w)
    return w + [b, loss]
