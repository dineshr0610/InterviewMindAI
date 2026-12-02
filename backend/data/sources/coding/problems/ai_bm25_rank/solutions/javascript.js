function bm25Rank(docs, query, k1, b, k) {
  const tok = (s) => s.toLowerCase().match(/[a-z0-9]+/g) || [];
  const tfs = docs.map((d) => { const m = new Map(); for (const t of tok(d)) m.set(t, (m.get(t) || 0) + 1); return m; });
  const lens = docs.map((d) => tok(d).length);
  const n = docs.length;
  if (n === 0) return [];
  const avgdl = lens.reduce((a, x) => a + x, 0) / n;
  const terms = [...new Set(tok(query))];
  const idf = new Map();
  for (const t of terms) {
    let df = 0;
    for (const m of tfs) if (m.has(t)) df++;
    idf.set(t, Math.log((n - df + 0.5) / (df + 0.5) + 1));
  }
  const scored = [];
  tfs.forEach((m, i) => {
    let s = 0;
    for (const t of terms) {
      const tf = m.get(t) || 0;
      if (tf > 0) s += idf.get(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * lens[i] / avgdl));
    }
    if (s > 0) scored.push([s, i]);
  });
  scored.sort((x, y) => (y[0] - x[0]) || (x[1] - y[1]));
  return scored.slice(0, k).map((x) => x[1]);
}
