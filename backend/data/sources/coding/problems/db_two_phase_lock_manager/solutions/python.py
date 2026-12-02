def lock_manager(requests):
    shared = {}       # item -> set of txns holding S
    exclusive = {}    # item -> txn holding X
    shrinking = set()
    out = []
    num = lambda t: int(t[1:])
    for req in requests:
        p = req.split(" ")
        t, op = p[0], p[1]
        if op == "C":
            for item in list(shared):
                shared[item].discard(t)
                if not shared[item]:
                    del shared[item]
            for item in [i for i, h in exclusive.items() if h == t]:
                del exclusive[item]
            shrinking.discard(t)
            out.append("COMMITTED")
            continue
        item = p[2]
        holds_s = t in shared.get(item, ())
        holds_x = exclusive.get(item) == t
        if op == "U":
            if holds_s or holds_x:
                if holds_s:
                    shared[item].discard(t)
                    if not shared[item]:
                        del shared[item]
                if holds_x:
                    del exclusive[item]
                shrinking.add(t)
                out.append("RELEASED")
            else:
                out.append("NOT_HELD")
            continue
        if t in shrinking:
            out.append("VIOLATION")
            continue
        if op == "S":
            if holds_s or holds_x:
                out.append("ALREADY_HELD")
            elif item in exclusive:
                out.append("DENIED " + exclusive[item])
            else:
                shared.setdefault(item, set()).add(t)
                out.append("GRANTED")
        else:
            if holds_x:
                out.append("ALREADY_HELD")
                continue
            others = {h for h in shared.get(item, ()) if h != t}
            if item in exclusive:
                others.add(exclusive[item])
            if others:
                out.append("DENIED " + ",".join(sorted(others, key=num)))
            else:
                if holds_s:
                    shared[item].discard(t)
                    if not shared[item]:
                        del shared[item]
                exclusive[item] = t
                out.append("UPGRADED" if holds_s else "GRANTED")
    return out
