def _quantile(sorted_vals, q):
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    if lo + 1 >= len(sorted_vals):
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[lo + 1] - sorted_vals[lo]) * (pos - lo)

def scale_train_test(train, test, method):
    d = len(train[0])
    n = len(train)
    centers, scales = [], []
    for j in range(d):
        col = [row[j] for row in train]
        if method == "standard":
            mean = sum(col) / n
            std = (sum((v - mean) ** 2 for v in col) / n) ** 0.5
            centers.append(mean)
            scales.append(std)
        elif method == "minmax":
            centers.append(min(col))
            scales.append(max(col) - min(col))
        else:
            s = sorted(col)
            centers.append(_quantile(s, 0.5))
            scales.append(_quantile(s, 0.75) - _quantile(s, 0.25))
    scales = [s if s != 0 else 1.0 for s in scales]
    return [[(row[j] - centers[j]) / scales[j] for j in range(d)] for row in test]
