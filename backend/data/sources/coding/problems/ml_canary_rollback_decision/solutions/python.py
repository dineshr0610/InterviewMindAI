def canary_decision(windows, policy):
    streak = healthy = violations = 0
    for i, w in enumerate(windows):
        if w["requests"] < policy["min_requests"]:
            continue
        if w["canary_error"] >= policy["hard_error_limit"]:
            return {"decision": "rollback", "window": i, "healthy": healthy, "violations": violations}
        bad = (w["canary_error"] - w["baseline_error"] > policy["max_error_delta"]
               or w["canary_p99_ms"] > w["baseline_p99_ms"] * policy["max_latency_ratio"])
        if bad:
            streak += 1
            violations += 1
            if streak >= policy["consecutive_violations"]:
                return {"decision": "rollback", "window": i, "healthy": healthy, "violations": violations}
        else:
            streak = 0
            healthy += 1
            if healthy >= policy["required_healthy"]:
                return {"decision": "promote", "window": i, "healthy": healthy, "violations": violations}
    return {"decision": "continue", "window": -1, "healthy": healthy, "violations": violations}
