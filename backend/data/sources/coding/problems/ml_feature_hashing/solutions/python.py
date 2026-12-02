def hash_features(rows, n_buckets):
    out = []
    for row in rows:
        vec = [0] * n_buckets
        for tok in row:
            h = 2166136261
            for b in tok.encode("utf-8"):
                h = ((h ^ b) * 16777619) & 0xFFFFFFFF
            vec[h % n_buckets] += -1 if h >> 31 else 1
        out.append(vec)
    return out
