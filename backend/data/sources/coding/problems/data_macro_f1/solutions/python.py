def macro_f1(y_true, y_pred):
    tp, fp, fn = {}, {}, {}
    labels = set(y_true) | set(y_pred)
    for t, p in zip(y_true, y_pred):
        if t == p:
            tp[t] = tp.get(t, 0) + 1
        else:
            fp[p] = fp.get(p, 0) + 1
            fn[t] = fn.get(t, 0) + 1
    total = 0.0
    for c in labels:
        a, b, d = tp.get(c, 0), fp.get(c, 0), fn.get(c, 0)
        precision = a / (a + b) if a + b else 0.0
        recall = a / (a + d) if a + d else 0.0
        total += 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return total / len(labels)
