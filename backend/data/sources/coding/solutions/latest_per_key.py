def latest_per_key(rows):
    latest = {}
    for key, ts, value in rows:
        if key not in latest or ts > latest[key][0]:
            latest[key] = (ts, value)
    return [[key, latest[key][1]] for key in sorted(latest)]
