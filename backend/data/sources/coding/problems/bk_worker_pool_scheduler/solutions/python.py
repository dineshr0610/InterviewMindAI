import heapq


def schedule_jobs(workers, timeout, jobs):
    pending = []  # (ready, id, duration, priority, attempt)
    for jid, arr, dur, pri in jobs:
        heapq.heappush(pending, (int(arr), jid.encode(), jid, int(dur), int(pri), 1))
    free = list(range(workers))
    heapq.heapify(free)
    running = []  # (end, worker, id, duration, priority, attempt, killed)
    ready = []
    lines = []
    makespan, max_wait = 0, 0
    while pending or running or ready:
        times = []
        if pending:
            times.append(pending[0][0])
        if running:
            times.append(running[0][0])
        t = min(times)
        while running and running[0][0] == t:
            end, w, jid, dur, pri, att, killed = heapq.heappop(running)
            heapq.heappush(free, w)
            if killed and att == 1:
                heapq.heappush(pending, (t, jid.encode(), jid, dur, pri, 2))
        while pending and pending[0][0] == t:
            r, key, jid, dur, pri, att = heapq.heappop(pending)
            heapq.heappush(ready, (-pri, r, key, jid, dur, att))
        while free and ready:
            negp, r, key, jid, dur, att = heapq.heappop(ready)
            w = heapq.heappop(free)
            run = min(dur, timeout)
            killed = dur > timeout
            lines.append((t, w, "%s#%d w%d %d-%d %s" % (jid, att, w, t, t + run, "timeout" if killed else "done")))
            max_wait = max(max_wait, t - r)
            makespan = max(makespan, t + run)
            heapq.heappush(running, (t + run, w, jid, dur, -negp, att, killed))
        if not pending and not running:
            break
    lines.sort(key=lambda x: (x[0], x[1]))
    return [l for _t, _w, l in lines] + ["makespan=%d" % makespan, "max_wait=%d" % max_wait]
