def idempotency_events(lease, events):
    keys = {}       # key -> dict(state, owner, fp, until, status)
    began = {}      # req -> key
    out = []
    for ev in events:
        t, kind, req = int(ev[0]), ev[1], ev[2]
        if kind == "begin":
            key, fp = ev[3], ev[4]
            began[req] = key
            s = keys.get(key)
            if s is None or s["state"] == "free":
                keys[key] = {"state": "progress", "owner": req, "fp": fp, "until": t + lease, "status": None}
                out.append("claimed")
            elif s["fp"] != fp:
                out.append("422 mismatch")
            elif s["state"] == "completed":
                out.append("replay %s" % s["status"])
            elif t < s["until"]:
                out.append("409 in progress")
            else:
                s["owner"], s["until"] = req, t + lease
                out.append("claimed takeover")
        else:
            status = int(ev[3])
            key = began.get(req)
            s = keys.get(key)
            if s is None or s["state"] != "progress" or s["owner"] != req:
                out.append("discarded")
            elif status >= 500:
                s["state"] = "free"
                s["owner"] = None
                out.append("released")
            else:
                s["state"], s["status"], s["owner"] = "completed", status, None
                out.append("stored %d" % status)
    return out
