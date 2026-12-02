function macroF1(yTrue, yPred) {
  const tp = new Map(), fp = new Map(), fn = new Map();
  const inc = (m, k) => m.set(k, (m.get(k) || 0) + 1);
  const labels = new Set([...yTrue, ...yPred]);
  for (let i = 0; i < yTrue.length; i++) {
    if (yTrue[i] === yPred[i]) inc(tp, yTrue[i]);
    else { inc(fp, yPred[i]); inc(fn, yTrue[i]); }
  }
  let total = 0;
  for (const c of labels) {
    const a = tp.get(c) || 0, b = fp.get(c) || 0, d = fn.get(c) || 0;
    const p = a + b ? a / (a + b) : 0;
    const r = a + d ? a / (a + d) : 0;
    total += p + r ? (2 * p * r) / (p + r) : 0;
  }
  return total / labels.size;
}
