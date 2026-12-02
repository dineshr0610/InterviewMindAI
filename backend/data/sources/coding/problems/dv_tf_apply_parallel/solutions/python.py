import heapq


def apply_schedule(resources, parallelism):
    info = {r["address"]: r for r in resources}
    for r in sorted(resources, key=lambda r: r["address"]):
        for d in sorted(r.get("depends_on", [])):
            if d not in info:
                return [f"ERROR unknown dependency {d} in {r['address']}"]
    # cycle check (DFS colouring)
    color = {}

    def dfs(a):
        color[a] = 1
        for d in info[a].get("depends_on", []):
            if color.get(d) == 1 or (color.get(d) is None and dfs(d)):
                return True
        color[a] = 2
        return False

    for a in sorted(info):
        if a not in color and dfs(a):
            return ["ERROR dependency cycle"]

    status = {}          # address -> "ok" | "failed" | "skipped"
    times = {}
    pending = set(info)
    running = []         # heap of (end, address)
    t = 0
    while pending or running:
        # 1. finish everything ending at t
        while running and running[0][0] == t:
            end, a = heapq.heappop(running)
            status[a] = "failed" if info[a].get("fails") else "ok"
        # 2. skip resources whose dependency failed or was skipped (cascade)
        changed = True
        while changed:
            changed = False
            for a in sorted(pending):
                if any(status.get(d) in ("failed", "skipped") for d in info[a].get("depends_on", [])):
                    status[a] = "skipped"
                    pending.discard(a)
                    changed = True
        # 3. start ready resources in address order while slots are free
        ready = sorted(a for a in pending if all(status.get(d) == "ok" for d in info[a].get("depends_on", [])))
        for a in ready:
            if len(running) >= parallelism:
                break
            pending.discard(a)
            times[a] = (t, t + info[a]["duration"])
            heapq.heappush(running, (t + info[a]["duration"], a))
        if running:
            t = running[0][0]
        elif pending:
            break  # cannot happen without cycles
    lines = []
    for a in sorted(times, key=lambda x: (times[x][0], x)):
        s, e = times[a]
        lines.append(f"{a} {'failed' if status[a] == 'failed' else 'created'} start={s} end={e}")
    for a in sorted(x for x in status if status[x] == "skipped"):
        lines.append(f"{a} skipped")
    total = max((e for s, e in times.values()), default=0)
    failed = any(v == "failed" for v in status.values())
    lines.append(f"{'Error' if failed else 'Apply complete'} after {total}s")
    return lines
