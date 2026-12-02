function logLoss(labels, probabilities, eps) {
  if (labels.length === 0) return 0;
  let total = 0;
  labels.forEach((y, i) => {
    const row = probabilities[i].map((p) => Math.min(Math.max(p, eps), 1 - eps));
    const s = row.reduce((a, b) => a + b, 0);
    total += Math.log(s) - Math.log(row[y]);
  });
  return total / labels.length;
}
