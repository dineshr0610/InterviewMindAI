function histogramQuantiles(start, end, quantiles) {
  const num = (le) => (le === "+Inf" ? Infinity : parseFloat(le));
  const prevCount = new Map(start.map(([le, c]) => [num(le), c]));
  const rows = end.map(([le, c]) => {
    const b = num(le);
    const p = prevCount.has(b) ? prevCount.get(b) : 0;
    return { le: b, inc: c < p ? c : c - p };
  }).sort((a, b) => a.le - b.le);
  let running = -Infinity;
  for (const r of rows) { running = Math.max(running, r.inc); r.inc = running; }
  const valid = rows.length >= 2 && rows[rows.length - 1].le === Infinity && rows[rows.length - 1].inc > 0;
  return quantiles.map((phi) => {
    if (!valid) return null;
    const total = rows[rows.length - 1].inc;
    const rank = phi * total;
    let idx = 0;
    while (rows[idx].inc < rank) idx++;
    if (idx === rows.length - 1) return rows[rows.length - 2].le;
    const hi = rows[idx];
    const lo = idx === 0 ? null : rows[idx - 1];
    if (lo === null && hi.le <= 0) return hi.le;
    const lowerBound = lo === null ? 0 : lo.le;
    const countBelow = lo === null ? 0 : lo.inc;
    return lowerBound + (hi.le - lowerBound) * ((rank - countBelow) / (hi.inc - countBelow));
  });
}
