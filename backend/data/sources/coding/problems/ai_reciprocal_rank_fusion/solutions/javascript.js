function rrfFuse(rankings, k, topN) {
  const score = new Map(), best = new Map();
  for (const lst of rankings) {
    const seen = new Set();
    lst.forEach((id, i) => {
      if (seen.has(id)) return;
      seen.add(id);
      const r = i + 1;
      score.set(id, (score.get(id) || 0) + 1 / (k + r));
      best.set(id, Math.min(best.has(id) ? best.get(id) : r, r));
    });
  }
  const ids = [...score.keys()];
  ids.sort((a, b) => {
    const d = score.get(a) - score.get(b);
    if (Math.abs(d) >= 1e-9) return d > 0 ? -1 : 1;
    if (best.get(a) !== best.get(b)) return best.get(a) - best.get(b);
    return a < b ? -1 : a > b ? 1 : 0;
  });
  return ids.slice(0, topN);
}
