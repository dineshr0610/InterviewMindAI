def choose_index(indexes, equality_cols, range_col, order_by):
    eq = set(equality_cols)
    best = None
    for pos, spec in enumerate(indexes):
        name, cols = spec.split(":")
        cols = cols.split(",")
        used = 0
        while used < len(cols) and cols[used] in eq:
            used += 1
        eq_prefix = used
        if range_col and used < len(cols) and cols[used] == range_col:
            used += 1
        if used == 0:
            continue
        avoids_sort = bool(order_by) and eq_prefix < len(cols) and cols[eq_prefix] == order_by
        key = (-used, not avoids_sort, len(cols), pos)
        if best is None or key < best[0]:
            best = (key, name, cols[:used])
    if best is None:
        return ["FULL_SCAN", ""]
    return [best[1], ",".join(best[2])]
