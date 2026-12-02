function polynomialFeatures(rows, degree, interactionOnly, includeBias) {
  if (rows.length === 0) return [];
  const d = rows[0].length;
  const terms = [];
  const rec = (start, left, acc) => {
    if (left === 0) { terms.push(acc.slice()); return; }
    for (let j = start; j < d; j++) { acc.push(j); rec(interactionOnly ? j + 1 : j, left - 1, acc); acc.pop(); }
  };
  for (let k = 1; k <= degree; k++) rec(0, k, []);
  return rows.map((row) => (includeBias ? [1] : []).concat(terms.map((t) => t.reduce((p, j) => p * row[j], 1))));
}
