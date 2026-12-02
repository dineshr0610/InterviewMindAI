from collections import deque


def lock_manager(events):
    holder = {}
    queues = {}
    held = {}        # T -> list of resources in acquisition order
    waiting = {}     # T -> resource
    out = []

    def num(t):
        return int(t[1:])

    def free(r):
        del holder[r]
        q = queues.get(r)
        if q:
            nxt = q.popleft()
            del waiting[nxt]
            holder[r] = nxt
            held.setdefault(nxt, []).append(r)
            out.append("%s granted %s" % (nxt, r))

    def abort(t):
        out.append("%s aborted" % t)
        r = waiting.pop(t, None)
        if r is not None:
            queues[r].remove(t)
        for res in held.pop(t, []):
            free(res)

    for ev in events:
        p = ev.split(" ")
        t = p[0]
        if p[1] == "acquire":
            r = p[2]
            if r not in holder:
                holder[r] = t
                held.setdefault(t, []).append(r)
                out.append("%s granted %s" % (t, r))
            elif holder[r] == t:
                out.append("%s granted %s" % (t, r))
            else:
                queues.setdefault(r, deque()).append(t)
                waiting[t] = r
                out.append("%s waits %s" % (t, r))
                cycle = [t]
                cur = holder[r]
                while cur != t and cur in waiting and cur not in cycle:
                    cycle.append(cur)
                    cur = holder[waiting[cur]]
                if cur == t:
                    members = sorted(cycle, key=num)
                    out.append("deadlock " + ",".join(members))
                    abort(members[-1])
        elif p[1] == "release":
            r = p[2]
            if holder.get(r) != t:
                out.append("%s error %s" % (t, r))
                continue
            held[t].remove(r)
            out.append("%s released %s" % (t, r))
            free(r)
        else:
            out.append("%s committed" % t)
            for r in held.pop(t, []):
                out.append("%s released %s" % (t, r))
                free(r)
    return out
