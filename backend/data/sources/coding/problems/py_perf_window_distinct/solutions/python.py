def distinct_per_window(user_ids, k):
    if k < 1:
        raise ValueError("k must be >= 1")
    n = len(user_ids)
    if k > n:
        return []
    counts = {}
    for u in user_ids[:k]:
        counts[u] = counts.get(u, 0) + 1
    result = [len(counts)]
    for i in range(k, n):
        enter, leave = user_ids[i], user_ids[i - k]
        counts[enter] = counts.get(enter, 0) + 1
        counts[leave] -= 1
        if counts[leave] == 0:
            del counts[leave]
        result.append(len(counts))
    return result
