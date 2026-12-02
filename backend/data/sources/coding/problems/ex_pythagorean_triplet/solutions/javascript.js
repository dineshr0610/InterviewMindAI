function tripletsWithSum(n) {
  // Euclid's formula: a = k(m^2 - q^2), b = k(2mq), c = k(m^2 + q^2), perimeter = 2km(m + q)
  const gcd = (x, y) => (y === 0 ? x : gcd(y, x % y));
  const found = [];
  for (let m = 2; 2 * m * (m + 1) <= n; m++) {
    for (let q = 1; q < m; q++) {
      if ((m - q) % 2 === 0 || gcd(m, q) !== 1) continue;
      const p = 2 * m * (m + q);
      if (n % p !== 0) continue;
      const k = n / p;
      let a = k * (m * m - q * q), b = k * 2 * m * q;
      if (a > b) [a, b] = [b, a];
      found.push([a, b, k * (m * m + q * q)]);
    }
  }
  return found.sort((x, y) => x[0] - y[0]);
}
