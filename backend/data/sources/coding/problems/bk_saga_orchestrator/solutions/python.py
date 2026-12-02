def run_saga(action_retries, comp_attempts, steps):
    parsed = []
    for s in steps:
        name, acts, comps = s.split("|")
        parsed.append((name, acts.split(","), comps.split(",")))
    log = []
    done = []
    failed = False
    for name, acts, comps in parsed:
        result = None
        for attempt in range(1 + action_retries):
            result = acts[min(attempt, len(acts) - 1)]
            log.append("do %s %s" % (name, result))
            if result != "timeout":
                break
        if result == "ok":
            done.append((name, comps))
            continue
        if result == "timeout":
            done.append((name, comps))
        failed = True
        break
    if not failed:
        return log + ["completed"]
    manual = False
    for name, comps in reversed(done):
        ok = False
        for attempt in range(comp_attempts):
            r = comps[min(attempt, len(comps) - 1)]
            log.append("undo %s %s" % (name, r))
            if r == "ok":
                ok = True
                break
        if not ok:
            log.append("manual " + name)
            manual = True
    return log + ["failed" if manual else "compensated"]
