from collections import defaultdict

def stratified_kfold(labels, k):
    n = len(labels)
    if k < 2 or k > n:
        return []
    groups = defaultdict(list)
    for i, label in enumerate(labels):
        groups[label].append(i)
    folds = [[] for _ in range(k)]
    counter = 0
    for label in sorted(groups):
        for i in groups[label]:
            folds[counter % k].append(i)
            counter += 1
    return [sorted(f) for f in folds]
