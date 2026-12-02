def time_series_splits(n_samples, n_splits, test_size, gap, max_train_size):
    if n_splits < 1 or test_size < 1 or gap < 0:
        return []
    if n_samples - n_splits * test_size - gap <= 0:
        return []
    out = []
    for i in range(n_splits):
        test_start = n_samples - (n_splits - i) * test_size
        train_end = test_start - gap
        train_start = max(0, train_end - max_train_size) if max_train_size > 0 else 0
        out.append([train_start, train_end, test_start, test_start + test_size])
    return out
