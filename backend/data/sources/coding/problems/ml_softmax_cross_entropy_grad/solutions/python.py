import math

def softmax_cross_entropy(logits, labels):
    grad = [[0.0] * len(row) for row in logits]
    kept = [i for i, y in enumerate(labels) if y != -1]
    m = len(kept)
    if m == 0:
        return {"loss": 0.0, "grad": grad}
    loss = 0.0
    for i in kept:
        row = logits[i]
        mx = max(row)
        exps = [math.exp(v - mx) for v in row]
        total = sum(exps)
        y = labels[i]
        loss -= (row[y] - mx) - math.log(total)
        for c, e in enumerate(exps):
            grad[i][c] = (e / total - (1.0 if c == y else 0.0)) / m
    return {"loss": loss / m, "grad": grad}
