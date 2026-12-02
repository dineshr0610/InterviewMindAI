from collections import deque


def process_queue(max_deliveries, messages):
    q = deque((m[0], int(m[1]), int(m[2]), m[3].split(","), 0) for m in messages)
    out, dlq = [], []
    t = 0
    while q:
        mid, enq, ttl, outcomes, n = q.popleft()
        if ttl > 0 and t >= enq + ttl:
            out.append("t=%d %s dlq:expired" % (t, mid))
            dlq.append(mid)
        else:
            n += 1
            r = outcomes[min(n, len(outcomes)) - 1]
            if r == "ok":
                out.append("t=%d %s ok" % (t, mid))
            elif r == "fatal":
                out.append("t=%d %s dlq:fatal" % (t, mid))
                dlq.append(mid)
            elif n >= max_deliveries:
                out.append("t=%d %s dlq:max_deliveries" % (t, mid))
                dlq.append(mid)
            else:
                out.append("t=%d %s retry" % (t, mid))
                q.append((mid, enq, ttl, outcomes, n))
        t += 1
    out.append("dlq=" + (",".join(dlq) or "-"))
    return out
