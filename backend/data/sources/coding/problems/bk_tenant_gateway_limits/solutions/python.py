def gateway(plans, tenants, global_cap, events):
    plan = {}
    for p in plans:
        name, per_min, conc = p.split(":")
        plan[name] = (int(per_min), int(conc))
    limits = {}
    for x in tenants:
        tn, pn = x.split(":")
        limits[tn] = plan[pn]
    inflight = {}
    count = {}
    window = {}
    total = 0
    out = []
    for ev in events:
        t = int(ev[1])
        if ev[0] == "end":
            tn = inflight.pop(ev[2], None)
            if tn is None:
                out.append("ignored")
            else:
                count[tn] -= 1
                total -= 1
                out.append("done")
            continue
        tn, rid = ev[2], ev[3]
        if tn not in limits:
            out.append("401")
            continue
        per_min, conc = limits[tn]
        w = t // 60000
        if window.get(tn, (None, 0))[0] != w:
            window[tn] = (w, 0)
        if count.get(tn, 0) >= conc:
            out.append("429 concurrency")
        elif window[tn][1] >= per_min:
            out.append("429 quota retry_after=%d" % ((w + 1) * 60000 - t))
        elif total >= global_cap:
            out.append("503 overloaded")
        else:
            window[tn] = (w, window[tn][1] + 1)
            count[tn] = count.get(tn, 0) + 1
            total += 1
            inflight[rid] = tn
            out.append("200")
    return out
