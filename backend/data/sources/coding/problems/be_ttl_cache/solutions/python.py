from collections import OrderedDict


def ttl_cache(capacity, operations):
    store = OrderedDict()            # key -> (value, expires_at or None); order = least recently used first
    out = []

    def live(key, now):
        entry = store.get(key)
        if entry is None:
            return None
        if entry[1] is not None and now >= entry[1]:
            del store[key]
            return None
        return entry

    def purge(now):
        for key in [k for k, e in store.items() if e[1] is not None and now >= e[1]]:
            del store[key]

    for op in operations:
        kind, now = op[0], int(op[1])
        if kind == "set":
            key, value, ttl = op[2], op[3], int(op[4])
            expires = now + ttl if ttl > 0 else None
            if live(key, now) is None:
                purge(now)
                if len(store) >= capacity:
                    store.popitem(last=False)
            store[key] = (value, expires)
            store.move_to_end(key)
        elif kind == "get":
            entry = live(op[2], now)
            if entry is None:
                out.append("null")
            else:
                store.move_to_end(op[2])
                out.append(entry[0])
        elif kind == "del":
            if live(op[2], now) is None:
                out.append("0")
            else:
                del store[op[2]]
                out.append("1")
        elif kind == "size":
            purge(now)
            out.append(str(len(store)))
    return out
