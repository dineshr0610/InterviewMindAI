def hpa_replicas(current, min_replicas, max_replicas, target_percent, request_millicores, usages, window):
    history = []
    out = []
    c = current
    for usage in usages:
        if c > max_replicas or c < min_replicas:
            rec = min(max(c, min_replicas), max_replicas)
        elif usage < 0:
            rec = c
        else:
            total_target = target_percent * c * request_millicores
            observed = usage * 100
            if abs(observed - total_target) * 10 <= total_target:
                rec = c
            else:
                per_pod = target_percent * request_millicores
                rec = -(-observed // per_pod)
            rec = min(max(rec, min_replicas), max_replicas)
        history.append(rec)
        if rec > c:
            c = min(rec, max(2 * c, c + 4))
        elif rec < c:
            c = min(c, max(history[-window:]))
        out.append(c)
    return out
