def token_bucket(capacity, refill_per_sec, timestamps, costs):
    full = capacity * 1000            # work in thousandths of a token so refills stay exact
    level = full
    last = timestamps[0] if timestamps else 0
    out = []
    for t, cost in zip(timestamps, costs):
        level = min(full, level + (t - last) * refill_per_sec)
        last = t
        if level >= cost * 1000:
            level -= cost * 1000
            out.append(True)
        else:
            out.append(False)
    return out
