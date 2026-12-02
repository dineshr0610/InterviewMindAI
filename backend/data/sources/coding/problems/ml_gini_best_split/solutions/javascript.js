function bestGiniSplit(features, labels) {
  const n = features.length, d = features[0].length;
  const total = new Map();
  for (const y of labels) total.set(y, (total.get(y) || 0) + 1);
  let sq = 0;
  for (const c of total.values()) sq += c * c;
  let best = null;
  for (let j = 0; j < d; j++) {
    const order = [...Array(n).keys()].sort((a, b) => features[a][j] - features[b][j]);
    const left = new Map(), right = new Map(total);
    let sl = 0, sr = sq;
    for (let pos = 0; pos < n - 1; pos++) {
      const i = order[pos], y = labels[i];
      const l = left.get(y) || 0, r = right.get(y);
      sl += 2 * l + 1; left.set(y, l + 1);
      sr -= 2 * r - 1; right.set(y, r - 1);
      const a = features[i][j], b = features[order[pos + 1]][j];
      if (a === b) continue;
      const nl = pos + 1, nr = n - nl;
      const imp = 1 - (sl / nl + sr / nr) / n;
      if (best === null || imp < best[2] - 1e-9) best = [j, (a + b) / 2, imp];
    }
  }
  return best === null ? [-1, 0, 1 - sq / (n * n)] : best;
}
