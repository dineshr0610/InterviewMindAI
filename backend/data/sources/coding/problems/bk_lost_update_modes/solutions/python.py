from collections import deque


def simulate_updates(mode, initial, schedule):
    bal, version = initial, 0
    tx = {}  # name -> dict(read, ver, buf)
    out = []
    holder = None
    waiters = deque()
    deferred = {}

    def run(name, step):
        nonlocal bal, version, holder
        parts = step.split(" ")
        st = tx.setdefault(name, {})
        if parts[0] == "read":
            st["read"], st["ver"] = bal, version
            out.append("%s read %d" % (name, bal))
        elif parts[0] == "write":
            new = st["read"] + int(parts[1])
            if mode == "optimistic":
                st["buf"] = new
            else:
                bal = new
            out.append("%s write %d" % (name, new))
        else:
            if mode == "optimistic":
                if st["ver"] != version:
                    out.append("%s abort" % name)
                    return
                bal, version = st["buf"], version + 1
            out.append("%s commit" % name)
            if mode == "pessimistic":
                holder = None
                while waiters and holder is None:
                    nxt = waiters.popleft()
                    holder = nxt
                    for s in deferred.pop(nxt):
                        run(nxt, s)

    for item in schedule:
        name, step = item.split(" ", 1)
        if mode == "pessimistic":
            if name in deferred:
                deferred[name].append(step)
                continue
            if step == "read":
                if holder is not None and holder != name:
                    deferred[name] = [step]
                    waiters.append(name)
                    out.append("%s wait" % name)
                    continue
                holder = name
        run(name, step)
    out.append("balance=%d" % bal)
    return out
