def compose_up(services):
    deps = {}
    for name, svc in services.items():
        d = svc.get("depends_on") or {}
        if isinstance(d, list):
            d = {x: "service_started" for x in d}
        deps[name] = d
    for name in sorted(services):
        for dep in sorted(deps[name]):
            if dep not in services:
                return [f"ERROR unknown service {dep}"]

    state = {}  # name -> ("ok", start) | ("fail", reason)
    visiting = set()

    class Cycle(Exception):
        pass

    def resolve(name):
        if name in state:
            return state[name]
        if name in visiting:
            raise Cycle()
        visiting.add(name)
        start = 0
        outcome = None
        for dep in sorted(deps[name]):
            cond = deps[name][dep]
            res = resolve(dep)
            if outcome is not None:
                continue
            if res[0] == "fail":
                outcome = ("fail", f"{dep} failed to start")
                continue
            info = services[dep]
            if cond == "service_started":
                ready = res[1]
            elif cond == "service_healthy":
                hc = info.get("healthcheck")
                if hc is None:
                    outcome = ("fail", f"{dep} has no healthcheck")
                    continue
                if hc.get("fails"):
                    outcome = ("fail", f"{dep} is unhealthy")
                    continue
                ready = res[1] + hc["healthy_after"]
            else:
                if info.get("exits_after") is None:
                    outcome = ("fail", f"{dep} did not complete")
                    continue
                code = info.get("exit_code", 0)
                if code != 0:
                    outcome = ("fail", f"{dep} exited with code {code}")
                    continue
                ready = res[1] + info["exits_after"]
            start = max(start, ready)
        visiting.discard(name)
        state[name] = outcome or ("ok", start)
        return state[name]

    try:
        for name in sorted(services):
            resolve(name)
    except Cycle:
        return ["ERROR cycle"]
    ok = sorted((v[1], n) for n, v in state.items() if v[0] == "ok")
    bad = sorted((n, v[1]) for n, v in state.items() if v[0] == "fail")
    return [f"{n} started at {t}" for t, n in ok] + [f"{n} failed: {r}" for n, r in bad]
