function averagePrecision(labels, scores) {
  const byScore = new Map();
  for (let i = 0; i < labels.length; i++) {
    const e = byScore.get(scores[i]) || [0, 0];
    e[labels[i] === 1 ? 0 : 1]++;
    byScore.set(scores[i], e);
  }
  const positives = labels.filter((y) => y === 1).length;
  if (positives === 0) return 0;
  const keys = [...byScore.keys()].sort((a, b) => b - a);
  let tp = 0, fp = 0, prev = 0, ap = 0;
  for (const k of keys) {
    const [p, f] = byScore.get(k);
    tp += p; fp += f;
    const r = tp / positives;
    ap += (r - prev) * (tp / (tp + fp));
    prev = r;
  }
  return ap;
}
