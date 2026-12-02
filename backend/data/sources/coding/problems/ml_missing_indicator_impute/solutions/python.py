def impute_with_indicators(train, test):
    d = len(train[0])
    sums = [0.0] * d
    counts = [0] * d
    missing = [False] * d
    for row in train:
        for j, v in enumerate(row):
            if v is None:
                missing[j] = True
            else:
                sums[j] += v
                counts[j] += 1
    fill = [sums[j] / counts[j] if counts[j] else 0.0 for j in range(d)]
    flagged = [j for j in range(d) if missing[j]]
    out = []
    for row in test:
        vals = [float(fill[j]) if v is None else float(v) for j, v in enumerate(row)]
        vals += [1.0 if row[j] is None else 0.0 for j in flagged]
        out.append(vals)
    return out
