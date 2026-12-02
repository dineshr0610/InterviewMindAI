function ksDrift(reference, current, alpha) {
  const n = reference.length, m = current.length;
  if (n === 0 || m === 0) return [0, 0, 0];
  const a = reference.slice().sort((x, y) => x - y), b = current.slice().sort((x, y) => x - y);
  const upper = (arr, x) => { let lo = 0, hi = arr.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (arr[mid] <= x) lo = mid + 1; else hi = mid; } return lo; };
  let d = 0;
  for (const x of a.concat(b)) d = Math.max(d, Math.abs(upper(a, x) / n - upper(b, x) / m));
  const crit = Math.sqrt(-Math.log(alpha / 2) / 2) * Math.sqrt((n + m) / (n * m));
  return [d, crit, d > crit ? 1 : 0];
}
