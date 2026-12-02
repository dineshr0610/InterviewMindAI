function mmrSelect(query, docs, k, lambda_) {
  const unit = (v) => { const n = Math.sqrt(v.reduce((s, x) => s + x * x, 0)); return n > 0 ? v.map((x) => x / n) : v.map(() => 0); };
  const dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s; };
  const q = unit(query);
  const units = docs.map(unit);
  const rel = units.map((u) => dot(q, u));
  const red = new Array(docs.length).fill(0);
  const taken = new Array(docs.length).fill(false);
  const chosen = [];
  const limit = Math.min(k, docs.length);
  while (chosen.length < limit) {
    let best = -1, bestScore = null;
    for (let i = 0; i < docs.length; i++) {
      if (taken[i]) continue;
      const score = lambda_ * rel[i] - (1 - lambda_) * red[i];
      if (bestScore === null || score > bestScore) { best = i; bestScore = score; }
    }
    chosen.push(best);
    taken[best] = true;
    for (let i = 0; i < docs.length; i++) {
      if (taken[i]) continue;
      const s = dot(units[i], units[best]);
      if (chosen.length === 1 || s > red[i]) red[i] = s;
    }
  }
  return chosen;
}
