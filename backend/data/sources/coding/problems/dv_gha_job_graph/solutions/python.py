def run_workflow(jobs, runners):
    order = [j["name"] for j in jobs]
    job = {j["name"]: j for j in jobs}
    for name in order:
        for n in job[name].get("needs", []):
            if n not in job:
                return [f"ERROR {name} needs unknown job {n}"]
    ancestors = {}
    visiting = set()

    def anc(name):
        if name in ancestors:
            return ancestors[name]
        if name in visiting:
            raise ValueError("cycle")
        visiting.add(name)
        out = set()
        for n in job[name].get("needs", []):
            out |= {n} | anc(n)
        visiting.discard(name)
        ancestors[name] = out
        return out

    try:
        for name in order:
            anc(name)
    except ValueError:
        return ["ERROR cycle"]

    result, start, end, hit = {}, {}, {}, {}
    queue = []                     # (ready_time, workflow index, name)
    running = {}                   # name -> end time
    caches = set()
    waiting = set(order)
    t = 0
    while waiting or queue or running:
        for name in [n for n, e in running.items() if e == t]:
            del running[name]
            result[name] = job[name]["result"]
            c = job[name].get("cache")
            if c and result[name] == "success":
                caches.add(c["key"])
        progress = True
        while progress:
            progress = False
            for name in order:
                if name not in waiting:
                    continue
                needs = job[name].get("needs", [])
                if not all(n in result for n in needs):
                    continue
                waiting.discard(name)
                progress = True
                cond = job[name].get("if", "success()")
                if cond == "always()":
                    ok = True
                elif cond == "failure()":
                    ok = any(result.get(a) == "failure" for a in ancestors[name])
                else:
                    ok = all(result[n] == "success" for n in needs)
                if ok:
                    queue.append((t, order.index(name), name))
                else:
                    result[name] = "skipped"
        queue.sort()
        while queue and len(running) < runners:
            _, _, name = queue.pop(0)
            c = job[name].get("cache")
            hit[name] = bool(c and c["key"] in caches)
            dur = c["cached_duration"] if hit[name] else job[name]["duration"]
            start[name], end[name] = t, t + dur
            running[name] = t + dur
        if running:
            t = min(running.values())
        elif waiting or queue:
            continue
    lines = []
    for name in order:
        if result[name] == "skipped":
            lines.append(f"{name} skipped")
        else:
            lines.append(f"{name} {result[name]} start={start[name]} end={end[name]}" + (" cache-hit" if hit[name] else ""))
    lines.append("workflow " + ("failure" if any(r == "failure" for r in result.values()) else "success"))
    return lines
