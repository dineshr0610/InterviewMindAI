function burnRateAlerts(minutes, budgetPpm, rules) {
  // Sliding-window sums maintained incrementally per distinct window length (no prefix arrays).
  const lengths = [...new Set(rules.flatMap((r) => [r.long, r.short]))];
  const sums = new Map(lengths.map((w) => [w, { total: 0n, errors: 0n }]));
  const active = new Map(rules.map((r) => [r.name, false]));
  const out = [];
  for (let m = 0; m < minutes.length; m++) {
    for (const w of lengths) {
      const s = sums.get(w);
      s.total += BigInt(minutes[m][0]);
      s.errors += BigInt(minutes[m][1]);
      if (m - w >= 0) {
        s.total -= BigInt(minutes[m - w][0]);
        s.errors -= BigInt(minutes[m - w][1]);
      }
    }
    const hot = (w, burn) => {
      const s = sums.get(w);
      // errors/total >= (burn/10) * budget_ppm / 1e6
      return s.total > 0n && s.errors * 10000000n >= BigInt(burn) * BigInt(budgetPpm) * s.total;
    };
    for (const r of rules) {
      const on = hot(r.long, r.burn_x10) && hot(r.short, r.burn_x10);
      if (on !== active.get(r.name)) {
        active.set(r.name, on);
        out.push(`${m} ${r.name} ${on ? "FIRING" : "RESOLVED"}`);
      }
    }
  }
  return out;
}
