def simulate_failover(n, timeout, events):
    up = [True] * (n + 1)
    log = [0] * (n + 1)
    quorum = n // 2 + 1
    leader, lost_at = 1, None
    out = []
    prev = 0

    def up_count():
        return sum(up[1:])

    def try_elect(limit):
        nonlocal leader, lost_at
        if leader is not None:
            return
        when = max(lost_at + timeout, prev)
        if when <= limit and up_count() >= quorum:
            best = max((i for i in range(1, n + 1) if up[i]), key=lambda i: (log[i], -i))
            leader, lost_at = best, None
            out.append(f"{when}: leader {best} elected (log {log[best]})")

    for ev in events:
        p = ev.split()
        t = int(p[0])
        try_elect(t)
        prev = t
        if p[1] == "down":
            x = int(p[2])
            up[x] = False
            if x == leader:
                leader, lost_at = None, t
                out.append(f"{t}: leader {x} lost")
        elif p[1] == "up":
            x = int(p[2])
            up[x] = True
            if leader is not None:
                log[x] = log[leader]
        else:
            if leader is None:
                out.append(f"{t}: write rejected (no leader)")
            elif up_count() < quorum:
                out.append(f"{t}: write rejected (no quorum)")
            else:
                log[leader] += 1
                for i in range(1, n + 1):
                    if up[i]:
                        log[i] = log[leader]
                out.append(f"{t}: write {log[leader]} committed by {leader}")
        try_elect(t)
    try_elect(float("inf"))
    return out
