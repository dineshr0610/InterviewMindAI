def diagnose_learning_curve(train_sizes, train_scores, val_scores, target, max_gap, min_gain):
    order = sorted(range(len(train_sizes)), key=lambda i: train_sizes[i])
    last = order[-1]
    gap = train_scores[last] - val_scores[last]
    gain = val_scores[last] - val_scores[order[-2]] if len(order) > 1 else 0.0
    if train_scores[last] < target:
        return "underfitting"
    if gap > max_gap:
        return "overfitting" if gain < min_gain else "needs_more_data"
    return "good_fit"
