def linreg_gradient_descent(features, targets, weights, bias, learning_rate, epochs):
    w = [float(v) for v in weights]
    b = float(bias)
    n = len(features)
    if n == 0:
        return w + [b]
    d = len(w)
    for _ in range(epochs):
        gw = [0.0] * d
        gb = 0.0
        for x, y in zip(features, targets):
            r = sum(w[j] * x[j] for j in range(d)) + b - y
            for j in range(d):
                gw[j] += r * x[j]
            gb += r
        scale = 2.0 / n
        w = [w[j] - learning_rate * scale * gw[j] for j in range(d)]
        b -= learning_rate * scale * gb
    return w + [b]
