def group_aggregate(rows, key, value):
    groups = {}
    for r in rows:
        g = r.get(key)
        if g is None:
            continue
        acc = groups.setdefault(g, {"count": 0, "sum": 0, "min": None, "max": None})
        v = r.get(value)
        if v is None:
            continue
        acc["count"] += 1
        acc["sum"] += v
        acc["min"] = v if acc["min"] is None else min(acc["min"], v)
        acc["max"] = v if acc["max"] is None else max(acc["max"], v)
    out = []
    for g in sorted(groups):
        a = groups[g]
        mean = a["sum"] / a["count"] if a["count"] else None
        out.append({"group": g, "count": a["count"], "sum": a["sum"], "mean": mean, "min": a["min"], "max": a["max"]})
    return out
