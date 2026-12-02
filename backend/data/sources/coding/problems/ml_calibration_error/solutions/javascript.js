function calibrationError(probabilities, labels, nBins) {
  const n = probabilities.length;
  if (n === 0) return [0, 0];
  const bins = new Map();
  probabilities.forEach((p, i) => {
    const b = Math.min(Math.floor(p * nBins), nBins - 1);
    if (!bins.has(b)) bins.set(b, []);
    bins.get(b).push(i);
  });
  let ece = 0, mce = 0;
  for (const idx of bins.values()) {
    const conf = idx.reduce((s, i) => s + probabilities[i], 0) / idx.length;
    const acc = idx.reduce((s, i) => s + labels[i], 0) / idx.length;
    const gap = Math.abs(acc - conf);
    ece += (idx.length / n) * gap;
    mce = Math.max(mce, gap);
  }
  return [ece, mce];
}
