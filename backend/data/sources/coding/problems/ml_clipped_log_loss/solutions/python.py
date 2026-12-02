import math

def log_loss(labels, probabilities, eps):
    if not labels:
        return 0.0
    total = 0.0
    for y, row in zip(labels, probabilities):
        clipped = [min(max(p, eps), 1 - eps) for p in row]
        total -= math.log(clipped[y] / sum(clipped))
    return total / len(labels)
