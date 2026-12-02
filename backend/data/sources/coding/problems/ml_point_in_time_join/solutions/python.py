def point_in_time_join(event_entities, event_times, feature_entities, feature_times, created_times, feature_values, ttl):
    rows = sorted(range(len(feature_entities)), key=lambda j: created_times[j])
    events = sorted(range(len(event_entities)), key=lambda i: event_times[i])
    best = {}
    out = [None] * len(event_entities)
    p = 0
    for i in events:
        t = event_times[i]
        while p < len(rows) and created_times[rows[p]] <= t:
            j = rows[p]
            key = (feature_times[j], created_times[j], j)
            ent = feature_entities[j]
            if ent not in best or key > best[ent]:
                best[ent] = key
            p += 1
        key = best.get(event_entities[i])
        if key is not None and not (ttl > 0 and t - key[0] > ttl):
            out[i] = feature_values[key[2]]
    return out
