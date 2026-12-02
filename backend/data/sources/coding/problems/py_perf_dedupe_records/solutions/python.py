def dedupe(records):
    seen = set()
    out = []
    for record in records:
        key = frozenset(record.items())
        if key not in seen:
            seen.add(key)
            out.append(record)
    return out
