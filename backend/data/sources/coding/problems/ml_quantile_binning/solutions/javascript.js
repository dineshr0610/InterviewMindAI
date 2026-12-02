function quantileBin(train, test, nBins) {
  const s = train.slice().sort((a, b) => a - b);
  const n = s.length;
  const edges = [];
  for (let k = 0; k <= nBins; k++) {
    const lo = Math.floor(((n - 1) * k) / nBins), rem = ((n - 1) * k) % nBins;
    const e = rem === 0 ? s[lo] : s[lo] + (s[lo + 1] - s[lo]) * (rem / nBins);
    if (!edges.length || edges[edges.length - 1] !== e) edges.push(e);
  }
  const interior = edges.slice(1, -1);
  return test.map((x) => interior.filter((e) => e <= x).length);
}
