def idempotency_results(window, requests):
    stored = {}                     # key -> (first processed time, fingerprint)
    out = []
    for ts, key, fingerprint, status in requests:
        t = int(ts)
        if key:
            entry = stored.get(key)
            if entry is not None and t < entry[0] + window:
                out.append("replay" if entry[1] == fingerprint else "conflict")
                continue
            stored.pop(key, None)
        out.append("process")
        if key and int(status) < 500:
            stored[key] = (t, fingerprint)
    return out
