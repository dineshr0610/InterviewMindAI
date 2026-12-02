def scd2_merge(dimension, source, load_date):
    OPEN = "9999-12-31"
    rows = [list(r) for r in dimension]
    current = {r[1]: r for r in rows if r[4] == OPEN}
    next_sk = max((int(r[0]) for r in rows), default=0) + 1
    incoming = dict((k, a) for k, a in source)
    for key in sorted(incoming):
        attr = incoming[key]
        cur = current.get(key)
        if cur is not None and cur[2] == attr:
            continue
        if cur is not None:
            cur[4] = load_date
        rows.append([str(next_sk), key, attr, load_date, OPEN])
        next_sk += 1
    for key, cur in current.items():
        if key not in incoming:
            cur[4] = load_date
    rows.sort(key=lambda r: (r[1], r[3]))
    return rows
