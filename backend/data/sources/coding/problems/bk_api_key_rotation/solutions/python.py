import hashlib


def _h(key):
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def key_service(ops):
    keys = {}      # hash -> [client, state, until]; state: active / deprecated / revoked
    active, deprecated = {}, {}
    counter = 0
    out = []

    def valid(h, t):
        k = keys[h]
        return k[1] == "active" or (k[1] == "deprecated" and t < k[2])

    def issue(client):
        nonlocal counter
        counter += 1
        key = "ak_%s_%d" % (client, counter)
        h = _h(key)
        keys[h] = [client, "active", None]
        active[client] = h
        return "%s %s" % (key, h[:12])

    for op in ops:
        kind, t = op[0], int(op[1])
        if kind == "create":
            if op[2] in active:
                out.append("exists")
            else:
                out.append(issue(op[2]))
        elif kind == "rotate":
            client, grace = op[2], int(op[3])
            if client not in active:
                out.append("404")
                continue
            if client in deprecated:
                keys[deprecated[client]][1] = "revoked"
            old = active[client]
            keys[old][1] = "deprecated"
            keys[old][2] = t + grace
            deprecated[client] = old
            out.append(issue(client))
        elif kind == "revoke":
            client = op[2]
            n = 0
            for h in (active.pop(client, None), deprecated.pop(client, None)):
                if h is not None:
                    if valid(h, t):
                        n += 1
                    keys[h][1] = "revoked"
            out.append("revoked %d" % n)
        else:
            h = _h(op[2])
            if h in keys and valid(h, t):
                k = keys[h]
                out.append("ok " + k[0] + (" deprecated" if k[1] == "deprecated" else ""))
            else:
                out.append("invalid")
    return out
