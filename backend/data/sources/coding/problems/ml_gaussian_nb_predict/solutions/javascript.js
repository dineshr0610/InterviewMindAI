function gaussianNbPredict(trainPoints, trainLabels, queries) {
  const n = trainPoints.length, d = trainPoints[0].length;
  const variance = (vals) => {
    const m = vals.reduce((s, v) => s + v, 0) / vals.length;
    return [vals.reduce((s, v) => s + (v - m) * (v - m), 0) / vals.length, m];
  };
  let big = 0;
  for (let j = 0; j < d; j++) big = Math.max(big, variance(trainPoints.map((r) => r[j]))[0]);
  const eps = big > 0 ? 1e-9 * big : 1e-9;
  const classes = [...new Set(trainLabels)].sort();
  const model = classes.map((c) => {
    const rows = trainPoints.filter((_, i) => trainLabels[i] === c);
    const stats = [];
    for (let j = 0; j < d; j++) {
      const [v, m] = variance(rows.map((r) => r[j]));
      stats.push([m, v + eps]);
    }
    return [c, Math.log(rows.length / n), stats];
  });
  return queries.map((x) => {
    let best = null, bestScore = -Infinity;
    for (const [c, prior, stats] of model) {
      let s = prior;
      stats.forEach(([m, v], j) => { s += -0.5 * Math.log(2 * Math.PI * v) - ((x[j] - m) * (x[j] - m)) / (2 * v); });
      if (best === null || s > bestScore) { best = c; bestScore = s; }
    }
    return best;
  });
}
