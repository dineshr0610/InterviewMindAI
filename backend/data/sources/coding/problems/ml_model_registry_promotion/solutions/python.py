import re

def _key(v):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-(.+))?", v)
    major, minor, patch, pre = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
    return (major, minor, patch, 1 if pre is None else 0, pre or "")

def promote_model(versions, policy):
    metric = policy["primary_metric"]
    higher = policy["higher_is_better"]
    prod = next((v for v in versions if v["stage"] == "production"), None)
    eligible, rejected = [], []
    for v in versions:
        if v["stage"] != "staging":
            continue
        value = v["metrics"].get(metric)
        latency = v["metrics"].get("latency_ms")
        reason = None
        if not v["checks_passed"]:
            reason = "checks_failed"
        elif value is None or latency is None:
            reason = "missing_metric"
        elif latency > policy["max_latency_ms"]:
            reason = "latency"
        elif prod is not None and _key(v["version"]) <= _key(prod["version"]):
            reason = "not_newer"
        elif prod is not None and prod["metrics"].get(metric) is not None:
            base = prod["metrics"][metric]
            better = value > base + policy["min_improvement"] if higher else value < base - policy["min_improvement"]
            if not better:
                reason = "no_improvement"
        if reason:
            rejected.append([v["version"], reason])
        else:
            eligible.append(v)
    winner = None
    if eligible:
        sign = 1 if higher else -1
        winner = max(eligible, key=lambda v: (sign * v["metrics"][metric], _key(v["version"])))
        for v in eligible:
            if v is not winner:
                rejected.append([v["version"], "outranked"])
    rejected.sort(key=lambda r: _key(r[0]))
    return {
        "promote": winner["version"] if winner else None,
        "archive": prod["version"] if (winner and prod) else None,
        "rejected": rejected,
    }
