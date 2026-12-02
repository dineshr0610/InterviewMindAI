function classificationReport(yTrue, yPred, zeroDivision) {
  const labels = [...new Set(yTrue.concat(yPred))].sort();
  const rows = labels.map((c) => {
    let tp = 0, fp = 0, fn = 0;
    for (let i = 0; i < yTrue.length; i++) {
      if (yPred[i] === c && yTrue[i] === c) tp++;
      else if (yPred[i] === c) fp++;
      else if (yTrue[i] === c) fn++;
    }
    const p = tp + fp > 0 ? tp / (tp + fp) : zeroDivision;
    const r = tp + fn > 0 ? tp / (tp + fn) : zeroDivision;
    return [p, r, p + r > 0 ? (2 * p * r) / (p + r) : 0, tp + fn];
  });
  const n = yTrue.length;
  const macro = [0, 1, 2].map((i) => rows.reduce((s, row) => s + row[i], 0) / rows.length).concat([n]);
  const weighted = [0, 1, 2].map((i) => rows.reduce((s, row) => s + row[i] * row[3], 0) / n).concat([n]);
  return rows.concat([macro, weighted]);
}
