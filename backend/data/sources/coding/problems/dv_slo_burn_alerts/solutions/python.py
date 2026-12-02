def burn_rate_alerts(minutes, budget_ppm, rules):
    n = len(minutes)
    tot = [0] * (n + 1)
    err = [0] * (n + 1)
    for i, (t, e) in enumerate(minutes):
        tot[i + 1] = tot[i] + t
        err[i + 1] = err[i] + e

    def burning(m, w, burn_x10):
        lo = max(0, m - w + 1)
        total = tot[m + 1] - tot[lo]
        errors = err[m + 1] - err[lo]
        return total > 0 and errors * 10_000_000 >= burn_x10 * budget_ppm * total

    state = {r["name"]: False for r in rules}
    out = []
    for m in range(n):
        for r in rules:
            firing = burning(m, r["long"], r["burn_x10"]) and burning(m, r["short"], r["burn_x10"])
            if firing != state[r["name"]]:
                state[r["name"]] = firing
                out.append(f"{m} {r['name']} {'FIRING' if firing else 'RESOLVED'}")
    return out
