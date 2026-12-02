function imputeWithIndicators(train, test) {
  const d = train[0].length;
  const fill = [], flagged = [];
  for (let j = 0; j < d; j++) {
    const seen = train.map((r) => r[j]).filter((v) => v !== null);
    fill.push(seen.length ? seen.reduce((a, b) => a + b, 0) / seen.length : 0);
    if (seen.length < train.length) flagged.push(j);
  }
  return test.map((row) => row.map((v, j) => (v === null ? fill[j] : v)).concat(flagged.map((j) => (row[j] === null ? 1 : 0))));
}
