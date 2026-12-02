from collections import deque


def breaker(window, min_calls, threshold, open_ms, probes, calls):
    state = "closed"
    outcomes = deque()
    fails = 0
    opened = 0
    ok_probes = 0
    out = []
    for ts, outcome in calls:
        t = int(ts)
        if state == "open" and t >= opened + open_ms:
            state, ok_probes = "half-open", 0
        if state == "open":
            out.append("reject open")
            continue
        if state == "half-open":
            if outcome == "fail":
                state, opened = "open", t
            else:
                ok_probes += 1
                if ok_probes == probes:
                    state = "closed"
                    outcomes.clear()
                    fails = 0
            out.append("probe " + state)
            continue
        outcomes.append(outcome)
        fails += outcome == "fail"
        if len(outcomes) > window:
            fails -= outcomes.popleft() == "fail"
        if len(outcomes) >= min_calls and 100 * fails >= threshold * len(outcomes):
            state, opened = "open", t
        out.append("pass " + state)
    return out
