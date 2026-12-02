function weekOverWeek(rows, weekStart) {
  const day = (s) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 86400000;
  const s0 = day(weekStart);
  const cur = new Map(), prev = new Map();
  for (const [date, metric, value] of rows) {
    const d = day(date);
    const target = d >= s0 && d <= s0 + 6 ? cur : d >= s0 - 7 && d < s0 ? prev : null;
    if (target) target.set(metric, (target.get(metric) || 0) + Number(value));
  }
  const metrics = [...new Set([...cur.keys(), ...prev.keys()])].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return metrics.map((m) => {
    const c = cur.get(m) || 0, p = prev.get(m) || 0;
    let change = "n/a";
    if (p !== 0) {
      const num = BigInt(c - p) * 1000n;
      const abs = num < 0n ? -num : num;
      const tenths = (2n * abs + BigInt(p)) / (2n * BigInt(p));
      change = tenths === 0n ? "0.0%" : `${num > 0n ? "+" : "-"}${tenths / 10n}.${tenths % 10n}%`;
    }
    return [m, String(c), String(p), change];
  });
}
