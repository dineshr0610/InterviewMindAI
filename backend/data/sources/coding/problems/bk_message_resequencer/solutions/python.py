import heapq


def resequence(gap_timeout, arrivals):
    nxt, buf, gap = {}, {}, {}
    timers = []
    out = []

    def drain(key):
        b = buf[key]
        while nxt[key] in b:
            s = nxt[key]
            out.append("deliver %s %d %s" % (key, s, b.pop(s)))
            nxt[key] = s + 1

    def fire(t):
        while timers and timers[0][0] <= t:
            when, kb, key, start = heapq.heappop(timers)
            if gap.get(key) != start or not buf.get(key):
                continue
            low = min(buf[key])
            out.append("skip %s %d-%d" % (key, nxt[key], low - 1))
            nxt[key] = low
            drain(key)
            if buf[key]:
                gap[key] = when
                heapq.heappush(timers, (when + gap_timeout, kb, key, when))
            else:
                gap.pop(key, None)

    for ts, key, sq, payload in arrivals:
        t, seq = int(ts), int(sq)
        fire(t)
        nxt.setdefault(key, 1)
        buf.setdefault(key, {})
        if seq < nxt[key] or seq in buf[key]:
            out.append("drop %s %d" % (key, seq))
        elif seq == nxt[key]:
            out.append("deliver %s %d %s" % (key, seq, payload))
            nxt[key] = seq + 1
            drain(key)
            if not buf[key]:
                gap.pop(key, None)
        else:
            if not buf[key]:
                gap[key] = t
                heapq.heappush(timers, (t + gap_timeout, key.encode(), key, t))
            buf[key][seq] = payload
    for key in sorted(buf, key=lambda s: s.encode()):
        if buf[key]:
            out.append("pending %s %s" % (key, ",".join(str(s) for s in sorted(buf[key]))))
    return out
