def group_notifications(events, route, horizon):
    by = route["group_by"]
    gw, gi, ri = route["group_wait"], route["group_interval"], route["repeat_interval"]
    groups = {}  # key -> dict(alerts, notified, last, next)
    out = []

    def key_of(labels):
        return ",".join(f"{k}={labels.get(k, '')}" for k in by) or "all"

    def flush(key, f):
        g = groups[key]
        firing = sorted(a for a, s in g["alerts"].items() if s == "firing")
        resolved = sorted(a for a, s in g["alerts"].items() if s == "resolved" and a in g["notified"])
        changed = set(firing) != g["notified"] or bool(resolved)
        repeat = g["last"] is not None and f - g["last"] >= ri and bool(firing)
        if changed or repeat:
            out.append(f"{f} [{key}] firing={','.join(firing) or '-'} resolved={','.join(resolved) or '-'}")
            g["notified"] = set(firing)
            g["last"] = f
        g["alerts"] = {a: s for a, s in g["alerts"].items() if s == "firing"}
        if not g["alerts"]:
            del groups[key]
        else:
            g["next"] = f + gi

    i = 0
    while True:
        times = [g["next"] for g in groups.values()]
        if i < len(events):
            times.append(events[i]["t"])
        if not times:
            break
        t = min(times)
        if t > horizon:
            break
        while i < len(events) and events[i]["t"] == t:
            ev = events[i]
            i += 1
            key = key_of(ev["labels"])
            if ev["status"] == "firing":
                if key not in groups:
                    groups[key] = {"alerts": {}, "notified": set(), "last": None, "next": t + gw}
                groups[key]["alerts"][ev["id"]] = "firing"
            elif key in groups and ev["id"] in groups[key]["alerts"]:
                groups[key]["alerts"][ev["id"]] = "resolved"
        for key in sorted(k for k, g in groups.items() if g["next"] == t):
            flush(key, t)
    return out
