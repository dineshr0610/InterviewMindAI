def successive_halving(min_resource, max_resource, eta, scores):
    rungs_usable = 0
    r = min_resource
    while r <= max_resource:
        rungs_usable += 1
        r *= eta
    survivors = list(range(len(scores)))
    rungs, total = [], 0
    resource = min_resource
    for k in range(rungs_usable):
        rungs.append({"resource": resource, "configs": sorted(survivors)})
        total += resource * len(survivors)
        ranked = sorted(survivors, key=lambda i: (-scores[i][k], i))
        if k == rungs_usable - 1 or len(survivors) == 1:
            return {"rungs": rungs, "winner": ranked[0], "total_resource": total}
        survivors = ranked[:max(1, len(survivors) // eta)]
        resource *= eta
