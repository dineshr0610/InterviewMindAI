from collections import Counter

def classification_report(y_true, y_pred, zero_division):
    tp = Counter(t for t, p in zip(y_true, y_pred) if t == p)
    true_cnt, pred_cnt = Counter(y_true), Counter(y_pred)
    rows = []
    for c in sorted(set(true_cnt) | set(pred_cnt)):
        p = tp[c] / pred_cnt[c] if pred_cnt[c] else zero_division
        r = tp[c] / true_cnt[c] if true_cnt[c] else zero_division
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        rows.append([p, r, f1, true_cnt[c]])
    n = len(y_true)
    macro = [sum(row[i] for row in rows) / len(rows) for i in range(3)] + [n]
    weighted = [sum(row[i] * row[3] for row in rows) / n for i in range(3)] + [n]
    return [[float(v) for v in row] for row in rows + [macro, weighted]]
