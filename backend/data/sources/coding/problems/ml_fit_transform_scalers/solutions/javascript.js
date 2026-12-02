function scaleTrainTest(train, test, method) {
  const d = train[0].length, n = train.length;
  const q = (s, p) => {
    const pos = (n - 1) * p, lo = Math.floor(pos);
    return lo + 1 >= n ? s[lo] : s[lo] + (s[lo + 1] - s[lo]) * (pos - lo);
  };
  const stats = [];
  for (let j = 0; j < d; j++) {
    const col = train.map((r) => r[j]);
    let c, sc;
    if (method === "standard") {
      c = col.reduce((a, b) => a + b, 0) / n;
      sc = Math.sqrt(col.reduce((a, v) => a + (v - c) * (v - c), 0) / n);
    } else if (method === "minmax") {
      c = Math.min(...col);
      sc = Math.max(...col) - c;
    } else {
      const s = col.slice().sort((a, b) => a - b);
      c = q(s, 0.5);
      sc = q(s, 0.75) - q(s, 0.25);
    }
    stats.push([c, sc === 0 ? 1 : sc]);
  }
  return test.map((row) => row.map((v, j) => (v - stats[j][0]) / stats[j][1]));
}
