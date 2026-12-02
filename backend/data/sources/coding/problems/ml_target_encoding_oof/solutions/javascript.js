function targetEncode(trainCategories, trainTargets, testCategories, smoothing, nFolds) {
  const n = trainCategories.length;
  const fit = (rows) => {
    let s = 0;
    const stats = new Map();
    for (const i of rows) {
      s += trainTargets[i];
      const e = stats.get(trainCategories[i]) || [0, 0];
      e[0]++; e[1] += trainTargets[i];
      stats.set(trainCategories[i], e);
    }
    const prior = s / rows.length;
    return (c) => {
      const e = stats.get(c);
      return e ? (e[1] + smoothing * prior) / (e[0] + smoothing) : prior;
    };
  };
  const encoders = [];
  for (let f = 0; f < nFolds; f++) {
    const rows = [];
    for (let i = 0; i < n; i++) if (i % nFolds !== f) rows.push(i);
    encoders.push(fit(rows));
  }
  const all = fit([...Array(n).keys()]);
  return [trainCategories.map((c, i) => encoders[i % nFolds](c)), testCategories.map(all)];
}
