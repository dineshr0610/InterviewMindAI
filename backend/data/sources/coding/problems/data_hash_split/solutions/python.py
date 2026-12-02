def hash_split(ids, validation_percent):
    out = []
    for s in ids:
        h = 2166136261
        for b in s.encode("ascii"):
            h ^= b
            h = (h * 16777619) % 4294967296
        out.append(h % 100 < validation_percent)
    return out
