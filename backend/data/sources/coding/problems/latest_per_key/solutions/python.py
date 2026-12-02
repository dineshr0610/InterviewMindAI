def latest_per_key(rows):
    latest = {}
    for key, ts, value in rows:
        t = int(ts)
        if key not in latest or t > latest[key][0]:
            latest[key] = (t, value)
    return [[key, latest[key][1]] for key in sorted(latest)]
