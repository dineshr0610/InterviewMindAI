def group_counts(rows):
    counts = {}
    for row in rows:
        key = row[0]
        counts[key] = counts.get(key, 0) + 1
    return counts
