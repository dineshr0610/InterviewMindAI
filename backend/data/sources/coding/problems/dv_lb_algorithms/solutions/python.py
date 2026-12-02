import heapq


def balance(backends, events, algorithm):
    names = [b["name"] for b in backends]
    weight = {b["name"]: b["weight"] for b in backends}
    healthy = {n: True for n in names}
    current = {n: 0 for n in names}
    active = {n: 0 for n in names}
    ends = []  # heap of (end_time, seq, backend)
    seq = 0
    out = []
    for ev in events:
        kind, t, arg = ev.split()
        t = int(t)
        while ends and ends[0][0] <= t:
            _, _, b = heapq.heappop(ends)
            active[b] -= 1
        if kind == "down":
            healthy[arg] = False
            current[arg] = 0
            continue
        if kind == "up":
            healthy[arg] = True
            continue
        pool = [n for n in names if healthy[n]]
        if not pool:
            out.append("503")
            continue
        if algorithm == "swrr":
            total = 0
            best = None
            for n in pool:
                current[n] += weight[n]
                total += weight[n]
                if best is None or current[n] > current[best]:
                    best = n
            current[best] -= total
        else:
            best = pool[0]
            for n in pool[1:]:
                if active[n] * weight[best] < active[best] * weight[n]:
                    best = n
        active[best] += 1
        seq += 1
        heapq.heappush(ends, (t + int(arg), seq, best))
        out.append(best)
    return out
