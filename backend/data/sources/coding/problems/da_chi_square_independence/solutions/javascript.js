function chiSquareIndependence(table) {
  if (table.length === 0) return [0.0, 0.0];
  const cols = table[0].length;
  const colSum = new Array(cols).fill(0);
  const rowsKept = table.filter((r) => r.reduce((s, x) => s + x, 0) > 0);
  rowsKept.forEach((r) => r.forEach((x, j) => { colSum[j] += x; }));
  const keep = [];
  for (let j = 0; j < cols; j++) if (colSum[j] > 0) keep.push(j);
  if (rowsKept.length < 2 || keep.length < 2) return [0.0, 0.0];
  const rowTot = rowsKept.map((r) => keep.reduce((s, j) => s + r[j], 0));
  const total = rowTot.reduce((s, x) => s + x, 0);
  let chi2 = 0;
  rowsKept.forEach((r, i) => {
    keep.forEach((j) => {
      const exp = (rowTot[i] * colSum[j]) / total;
      chi2 += ((r[j] - exp) ** 2) / exp;
    });
  });
  return [chi2, (rowsKept.length - 1) * (keep.length - 1)];
}
