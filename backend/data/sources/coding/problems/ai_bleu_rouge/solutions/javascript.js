function bleuRouge(candidate, references) {
  const tok = (s) => s.toLowerCase().split(/\s+/).filter((t) => t);
  const cand = tok(candidate), refs = references.map(tok), c = cand.length;
  if (c === 0) return [0, 0];
  const grams = (t, n) => {
    const m = new Map();
    for (let i = 0; i + n <= t.length; i++) { const g = t.slice(i, i + n).join("\u0001"); m.set(g, (m.get(g) || 0) + 1); }
    return m;
  };
  let logs = 0, m1 = 0;
  for (let n = 1; n <= 4; n++) {
    const cg = grams(cand, n), best = new Map();
    for (const r of refs) for (const [g, k] of grams(r, n)) best.set(g, Math.max(best.get(g) || 0, k));
    let m = 0;
    for (const [g, k] of cg) m += Math.min(k, best.get(g) || 0);
    const t = Math.max(c - n + 1, 0);
    if (n === 1) { m1 = m; if (m === 0) break; logs += Math.log(m / t); }
    else logs += Math.log((m + 1) / (t + 1));
  }
  let bleu = 0;
  if (m1 > 0) {
    let r = null;
    for (const x of refs) {
      const L = x.length;
      if (r === null || Math.abs(L - c) < Math.abs(r - c) || (Math.abs(L - c) === Math.abs(r - c) && L < r)) r = L;
    }
    const bp = c > r ? 1 : Math.exp(1 - r / c);
    bleu = bp * Math.exp(logs / 4);
  }
  let rouge = 0;
  for (const r of refs) {
    let prev = new Array(r.length + 1).fill(0);
    for (const x of cand) {
      const cur = [0];
      for (let j = 1; j <= r.length; j++) cur.push(x === r[j - 1] ? prev[j - 1] + 1 : Math.max(prev[j], cur[j - 1]));
      prev = cur;
    }
    const L = prev[r.length];
    if (L) { const p = L / c, rc = L / r.length; rouge = Math.max(rouge, (2 * p * rc) / (p + rc)); }
  }
  return [bleu, rouge];
}
