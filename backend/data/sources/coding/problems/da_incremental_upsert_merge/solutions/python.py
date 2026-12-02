def apply_changes(target, changes):
    state = {}
    for key, value, ts in target:
        state[key] = (value, ts, False)
    for op, key, value, ts in changes:
        current = state.get(key)
        if current is not None and ts <= current[1]:
            continue
        if op == "delete":
            state[key] = ("", ts, True)
        else:
            state[key] = (value, ts, False)
    return [[k, v, ts] for k, (v, ts, deleted) in sorted(state.items()) if not deleted]
