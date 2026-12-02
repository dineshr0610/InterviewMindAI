def chi_square_independence(table):
    rows = [r for r in table if sum(r) > 0]
    if not rows:
        return [0.0, 0.0]
    keep = [j for j in range(len(rows[0])) if sum(r[j] for r in rows) > 0]
    rows = [[r[j] for j in keep] for r in rows]
    if len(rows) < 2 or len(keep) < 2:
        return [0.0, 0.0]
    row_tot = [sum(r) for r in rows]
    col_tot = [sum(r[j] for r in rows) for j in range(len(keep))]
    total = sum(row_tot)
    chi2 = 0.0
    for i, r in enumerate(rows):
        for j, obs in enumerate(r):
            exp = row_tot[i] * col_tot[j] / total
            chi2 += (obs - exp) ** 2 / exp
    return [chi2, float((len(rows) - 1) * (len(keep) - 1))]
