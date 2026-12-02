function qaScores(predictions, golds) {
  const punct = new Set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~");
  const norm = (s) => [...s.toLowerCase()].filter((c) => !punct.has(c)).join("")
    .split(/\s+/).filter((t) => t && t !== "a" && t !== "an" && t !== "the");
  const f1 = (p, g) => {
    if (!p.length || !g.length) return p.length === g.length ? 1 : 0;
    const cnt = new Map();
    for (const t of g) cnt.set(t, (cnt.get(t) || 0) + 1);
    let common = 0;
    for (const t of p) if (cnt.get(t) > 0) { common++; cnt.set(t, cnt.get(t) - 1); }
    if (!common) return 0;
    const pr = common / p.length, rc = common / g.length;
    return (2 * pr * rc) / (pr + rc);
  };
  if (!predictions.length) return [0, 0];
  let em = 0, f = 0;
  predictions.forEach((pred, i) => {
    const p = norm(pred);
    let bestEm = 0, bestF = 0;
    for (const g of golds[i].map(norm)) {
      if (p.length === g.length && p.every((t, j) => t === g[j])) bestEm = 1;
      bestF = Math.max(bestF, f1(p, g));
    }
    em += bestEm; f += bestF;
  });
  return [em / predictions.length, f / predictions.length];
}
