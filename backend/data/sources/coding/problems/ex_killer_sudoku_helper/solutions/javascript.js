function combinations(total, size, exclude) {
  const res = [];
  for (let mask = 1; mask < 512; mask++) {
    const digits = [];
    for (let d = 1; d <= 9; d++) if (mask & (1 << (d - 1))) digits.push(d);
    if (digits.length !== size) continue;
    if (digits.some((d) => exclude.includes(d))) continue;
    if (digits.reduce((a, b) => a + b, 0) !== total) continue;
    res.push(digits);
  }
  res.sort((x, y) => { for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] - y[i]; return 0; });
  return res;
}
