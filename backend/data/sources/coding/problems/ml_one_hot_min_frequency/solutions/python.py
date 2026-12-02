from collections import Counter

def fit_one_hot(train_values, test_values, min_frequency, handle_unknown):
    counts = Counter(train_values)
    frequent = sorted(c for c, k in counts.items() if k >= min_frequency)
    has_infrequent = any(k < min_frequency for k in counts.values())
    columns = list(frequent)
    if has_infrequent or handle_unknown == "infrequent":
        columns.append("__infrequent__")
    index = {c: i for i, c in enumerate(frequent)}
    rows = []
    for v in test_values:
        row = [0] * len(columns)
        if v in index:
            row[index[v]] = 1
        elif v in counts or handle_unknown == "infrequent":
            row[-1] = 1
        elif handle_unknown == "error":
            return {"error": "unknown category: " + v}
        rows.append(row)
    return {"columns": columns, "rows": rows}
