import math

def select_model_one_se(complexities, fold_scores):
    stats = []
    for scores in fold_scores:
        k = len(scores)
        mean = sum(scores) / k
        se = math.sqrt(sum((s - mean) ** 2 for s in scores) / (k - 1)) / math.sqrt(k) if k > 1 else 0.0
        stats.append((mean, se))
    best = max(range(len(stats)), key=lambda i: (stats[i][0], -i))
    threshold = stats[best][0] - stats[best][1]
    ok = [i for i in range(len(stats)) if stats[i][0] >= threshold]
    return min(ok, key=lambda i: (complexities[i], -stats[i][0], i))
