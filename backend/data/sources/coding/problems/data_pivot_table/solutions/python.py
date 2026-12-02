def pivot_table(records, index, columns, values):
    cells = {}
    rows_seen, cols_seen = set(), set()
    for r in records:
        i, c = r[index], r[columns]
        rows_seen.add(i)
        cols_seen.add(c)
        cells[(i, c)] = cells.get((i, c), 0) + r[values]
    cols = sorted(cols_seen)
    return {"columns": cols,
            "rows": [[i] + [cells.get((i, c), 0) for c in cols] for i in sorted(rows_seen)]}
