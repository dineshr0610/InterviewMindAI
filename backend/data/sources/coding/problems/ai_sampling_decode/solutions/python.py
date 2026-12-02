import math


def sample_next_token(logits, temperature, top_k, top_p, u):
    n = len(logits)
    if temperature == 0:
        best = 0
        for i in range(1, n):
            if logits[i] > logits[best]:
                best = i
        return [best, 1]
    scaled = [x / temperature for x in logits]
    m = max(scaled)
    e = [math.exp(x - m) for x in scaled]
    z = sum(e)
    order = sorted(range(n), key=lambda i: (-e[i] / z, i))
    probs = [e[i] / z for i in order]
    if top_k > 0:
        order, probs = order[:top_k], probs[:top_k]
    s = sum(probs)
    probs = [p / s for p in probs]
    keep, acc = 0, 0.0
    for p in probs:
        keep += 1
        acc += p
        if acc >= top_p:
            break
    order, probs = order[:keep], probs[:keep]
    s = sum(probs)
    acc = 0.0
    for i, p in zip(order, probs):
        acc += p / s
        if acc > u:
            return [i, keep]
    return [order[-1], keep]
