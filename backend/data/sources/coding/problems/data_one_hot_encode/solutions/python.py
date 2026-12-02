def one_hot_encode(values, categories):
    index = {c: i for i, c in enumerate(categories)}
    rows = []
    for v in values:
        row = [0] * len(categories)
        if v in index:
            row[index[v]] = 1
        rows.append(row)
    return rows
