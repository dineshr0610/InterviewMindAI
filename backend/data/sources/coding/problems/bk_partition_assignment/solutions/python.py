def assign_partitions(strategy, topics, members):
    tparts = {}
    for t in topics:
        name, _, n = t.rpartition(":")
        tparts[name] = int(n)
    subs = {}
    for m in members:
        mid, _, ts = m.partition(":")
        subs[mid] = set(x for x in ts.split(",") if x)
    order = sorted(subs, key=lambda s: s.encode())
    tnames = sorted(tparts, key=lambda s: s.encode())
    got = {m: [] for m in order}
    unassigned = []
    if strategy == "range":
        for t in tnames:
            cs = [m for m in order if t in subs[m]]
            p = tparts[t]
            if not cs:
                unassigned += [(t, i) for i in range(p)]
                continue
            base, extra = divmod(p, len(cs))
            start = 0
            for i, m in enumerate(cs):
                size = base + (1 if i < extra else 0)
                got[m] += [(t, k) for k in range(start, start + size)]
                start += size
    else:
        pos = 0
        for t in tnames:
            for k in range(tparts[t]):
                chosen = None
                for step in range(len(order)):
                    m = order[(pos + step) % len(order)]
                    if t in subs[m]:
                        chosen = m
                        pos = (pos + step + 1) % len(order)
                        break
                if chosen is None:
                    unassigned.append((t, k))
                else:
                    got[chosen].append((t, k))

    def fmt(ps):
        ps = sorted(ps, key=lambda x: (x[0].encode(), x[1]))
        return ",".join("%s-%d" % x for x in ps) or "-"

    out = ["%s: %s" % (m, fmt(got[m])) for m in order]
    if unassigned:
        out.append("unassigned: " + fmt(unassigned))
    return out
