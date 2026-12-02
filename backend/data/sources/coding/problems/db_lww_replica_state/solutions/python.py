def replica_state(events, as_of):
    winner = {}
    for e in events:
        node, ts, key, value = e.split(" ")
        ts = int(ts)
        if ts > as_of:
            continue
        cand = (ts, node, value)
        if key not in winner or cand[:2] > winner[key][:2]:
            winner[key] = cand
    return [f"{k}={v[2]}" for k, v in sorted(winner.items()) if v[2] != "DEL"]
