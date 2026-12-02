def outbox_simulation(ops):
    rows = {}         # seq -> dict(tx, agg, payload, state)
    committed_tx = set()
    broker_up = True
    applied = {}      # agg -> (last seq, [payloads])
    dups = 0
    out = []
    for op in ops:
        kind = op[0]
        if kind == "insert":
            rows[int(op[2])] = {"tx": op[1], "agg": op[3], "payload": op[4], "state": "pending"}
        elif kind == "commit":
            for r in rows.values():
                if r["tx"] == op[1] and r["state"] == "pending":
                    r["state"] = "committed"
        elif kind == "rollback":
            for s in [s for s, r in rows.items() if r["tx"] == op[1] and r["state"] == "pending"]:
                del rows[s]
        elif kind == "broker":
            broker_up = op[1] == "up"
        else:
            limit = int(op[1])
            blocked = set()
            sent = []
            taken = 0
            for seq in sorted(rows):
                r = rows[seq]
                if r["state"] == "published":
                    continue
                if r["state"] == "pending" or r["agg"] in blocked or taken >= limit:
                    blocked.add(r["agg"])
                    continue
                taken += 1
                if not broker_up:
                    blocked.add(r["agg"])
                    continue
                sent.append(seq)
                last, lst = applied.get(r["agg"], (None, []))
                if last is None or seq > last:
                    lst.append(r["payload"])
                    applied[r["agg"]] = (seq, lst)
                else:
                    dups += 1
            if kind == "poll":
                for seq in sent:
                    rows[seq]["state"] = "published"
            out.append("%s %s" % (kind, ",".join(map(str, sent)) or "-"))
    for agg in sorted(applied, key=lambda a: a.encode()):
        out.append("%s %s" % (agg, ",".join(applied[agg][1])))
    out.append("duplicates=%d" % dups)
    return out
