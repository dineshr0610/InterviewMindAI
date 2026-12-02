function judgeLeaderboard(judgments, minScore, maxScore) {
  const last = new Map();
  for (const [system, item, judge, text] of judgments) {
    const key = JSON.stringify([system, item, judge]);
    last.delete(key);
    last.set(key, text);
  }
  const perItem = new Map();
  for (const [key, text] of last) {
    const [system, item] = JSON.parse(key);
    const t = text.replace(/^ +| +$/g, "");
    if (!/^-?[0-9]+$/.test(t)) continue;
    const v = parseInt(t, 10);
    if (v < minScore || v > maxScore) continue;
    const k = JSON.stringify([system, item]);
    if (!perItem.has(k)) perItem.set(k, []);
    perItem.get(k).push(v);
  }
  const perSystem = new Map();
  for (const [k, vals] of perItem) {
    const system = JSON.parse(k)[0];
    vals.sort((a, b) => a - b);
    const n = vals.length;
    const med = n % 2 ? vals[(n - 1) / 2] : (vals[n / 2 - 1] + vals[n / 2]) / 2;
    if (!perSystem.has(system)) perSystem.set(system, []);
    perSystem.get(system).push(med);
  }
  const rows = [...perSystem].map(([s, v]) => [v.reduce((a, b) => a + b, 0) / v.length, s]);
  rows.sort((a, b) => (b[0] - a[0]) || (a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0));
  const out = [];
  rows.forEach(([score, s], i) => {
    const rank = out.length && Math.abs(out[out.length - 1][2] - score) <= 1e-9 ? out[out.length - 1][0] : i + 1;
    out.push([rank, s, score]);
  });
  return out;
}
