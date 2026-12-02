def simulate_cache(ttl, stale, loads, requests):
    duration = {}
    for item in loads:
        k, _, d = item.rpartition(":")
        duration[k] = int(d)
    done, flight = {}, {}
    started = 0
    out = []
    for ts, key in requests:
        t = int(ts)
        if key in flight and flight[key] <= t:
            done[key] = flight.pop(key)
        v = done.get(key)
        if v is not None and t < v + ttl:
            out.append("hit")
        elif v is not None and t < v + ttl + stale:
            out.append("stale")
            if key not in flight:
                flight[key] = t + duration[key]
                started += 1
        elif key in flight:
            out.append("wait %d" % flight[key])
        else:
            flight[key] = t + duration[key]
            started += 1
            out.append("load %d" % flight[key])
    out.append("loads=%d" % started)
    return out
