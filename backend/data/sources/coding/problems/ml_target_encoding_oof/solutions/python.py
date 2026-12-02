from collections import defaultdict

def target_encode(train_categories, train_targets, test_categories, smoothing, n_folds):
    n = len(train_categories)
    total = defaultdict(lambda: [0, 0.0])
    fold = [defaultdict(lambda: [0, 0.0]) for _ in range(n_folds)]
    fold_n = [0] * n_folds
    fold_sum = [0.0] * n_folds
    for i, (c, y) in enumerate(zip(train_categories, train_targets)):
        f = i % n_folds
        total[c][0] += 1
        total[c][1] += y
        fold[f][c][0] += 1
        fold[f][c][1] += y
        fold_n[f] += 1
        fold_sum[f] += y
    grand_sum = sum(train_targets)

    def enc(cnt, s, prior):
        if cnt == 0:
            return prior
        return (s + smoothing * prior) / (cnt + smoothing)

    train_enc = []
    for i, c in enumerate(train_categories):
        f = i % n_folds
        prior = (grand_sum - fold_sum[f]) / (n - fold_n[f])
        cnt = total[c][0] - fold[f][c][0]
        s = total[c][1] - fold[f][c][1]
        train_enc.append(enc(cnt, s, prior))
    prior = grand_sum / n
    test_enc = [enc(total[c][0], total[c][1], prior) if c in total else prior for c in test_categories]
    return [train_enc, test_enc]
