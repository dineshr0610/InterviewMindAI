function regressionMetrics(yTrue, yPred) {
  const n = yTrue.length;
  const mean = yTrue.reduce((a, b) => a + b, 0) / n;
  const errs = yTrue.map((t, i) => yPred[i] - t);
  const mae = errs.reduce((s, e) => s + Math.abs(e), 0) / n;
  const ssRes = errs.reduce((s, e) => s + e * e, 0);
  const ssTot = yTrue.reduce((s, t) => s + (t - mean) * (t - mean), 0);
  const r2 = ssTot === 0 ? (ssRes === 0 ? 1 : 0) : 1 - ssRes / ssTot;
  const used = yTrue.map((t, i) => [t, errs[i]]).filter(([t]) => t !== 0);
  const mape = used.length ? used.reduce((s, [t, e]) => s + (100 * Math.abs(e)) / Math.abs(t), 0) / used.length : -1;
  return [mae, Math.sqrt(ssRes / n), r2, mape];
}
