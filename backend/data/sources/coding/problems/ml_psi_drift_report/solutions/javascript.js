function psiDriftReport(featureNames, reference, current, nBins) {
  const report = featureNames.map((name, f) => {
    const ref = reference[f], cur = current[f];
    const lo = Math.min(...ref), hi = Math.max(...ref);
    const w = (hi - lo) / nBins;
    const shares = (vals) => {
      const c = new Array(nBins).fill(0);
      for (const x of vals) c[w === 0 ? 0 : Math.min(Math.max(Math.floor((x - lo) / w), 0), nBins - 1)]++;
      return c.map((k) => (k === 0 ? 0.0001 : k / vals.length));
    };
    const e = shares(ref), a = shares(cur);
    let psi = 0;
    for (let b = 0; b < nBins; b++) psi += (a[b] - e[b]) * Math.log(a[b] / e[b]);
    return { feature: name, psi, status: psi < 0.1 ? "stable" : psi < 0.25 ? "moderate" : "significant" };
  });
  return report.sort((x, y) => (Math.abs(x.psi - y.psi) > 1e-9 ? y.psi - x.psi : x.feature < y.feature ? -1 : x.feature > y.feature ? 1 : 0));
}
