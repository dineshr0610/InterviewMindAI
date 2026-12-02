def impute_missing(rows, strategies):
    fill = {}
    for col, how in strategies.items():
        vals = [r[col] for r in rows if r.get(col) is not None]
        if not vals:
            fill[col] = None
        elif how == "median":
            s = sorted(vals)
            m = len(s) // 2
            fill[col] = s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2
        else:
            counts, first = {}, {}
            for i, v in enumerate(vals):
                counts[v] = counts.get(v, 0) + 1
                first.setdefault(v, i)
            fill[col] = min(counts, key=lambda v: (-counts[v], first[v]))
    out = []
    for r in rows:
        new = dict(r)
        for col, value in fill.items():
            if col in new and new[col] is None:   # never add keys the record does not have
                new[col] = value
        out.append(new)
    return out
