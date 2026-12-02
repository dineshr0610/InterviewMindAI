function reconcileBank(bank, ledger, toleranceDays) {
  const day = (s) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 86400000;
  const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const byAmount = new Map();
  for (const [id, date, amount] of ledger) {
    if (!byAmount.has(amount)) byAmount.set(amount, []);
    byAmount.get(amount).push([day(date), id]);
  }
  const used = new Set(), matchedBank = new Set(), matches = [];
  const order = [...bank].sort((a, b) => cmp(a[1], b[1]) || cmp(a[0], b[0]));
  for (const [id, date, amount] of order) {
    const d = day(date);
    let best = null;
    for (const [ld, lid] of byAmount.get(amount) || []) {
      if (used.has(lid) || Math.abs(ld - d) > toleranceDays) continue;
      const cand = [Math.abs(ld - d), ld, lid];
      const better = best === null
        || cand[0] < best[0]
        || (cand[0] === best[0] && (cand[1] < best[1] || (cand[1] === best[1] && cand[2] < best[2])));
      if (better) best = cand;
    }
    if (best) { used.add(best[2]); matchedBank.add(id); matches.push(`${id}=${best[2]}`); }
  }
  return [matches,
          bank.map((r) => r[0]).filter((x) => !matchedBank.has(x)).sort(cmp),
          ledger.map((r) => r[0]).filter((x) => !used.has(x)).sort(cmp)];
}
