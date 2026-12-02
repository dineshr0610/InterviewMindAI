function iqrOutliers(values) {
  const s = [...values].sort((a, b) => a - b);
  const n = s.length;
  const quantile = (q) => {
    const pos = (n - 1) * q;
    const lo = Math.floor(pos);
    if (lo + 1 >= n) return s[lo];
    return s[lo] + (s[lo + 1] - s[lo]) * (pos - lo);
  };
  const q1 = quantile(0.25), q3 = quantile(0.75);
  const iqr = q3 - q1;
  const low = q1 - 1.5 * iqr, high = q3 + 1.5 * iqr;
  const out = [];
  values.forEach((v, i) => { if (v < low || v > high) out.push(i); });
  return out;
}
