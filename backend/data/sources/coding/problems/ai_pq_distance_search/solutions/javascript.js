function pqSearch(codebooks, codes, query, m, k) {
  const ksub = Math.floor(codebooks.length / m);
  const s = Math.floor(query.length / m);
  const table = [];
  for (let j = 0; j < m; j++) {
    const row = [];
    for (let c = 0; c < ksub; c++) {
      const entry = codebooks[j * ksub + c];
      let d = 0;
      for (let t = 0; t < s; t++) { const x = query[j * s + t] - entry[t]; d += x * x; }
      row.push(d);
    }
    table.push(row);
  }
  const scored = codes.map((code, i) => {
    let d = 0;
    for (let j = 0; j < m; j++) d += table[j][code[j]];
    return [d, i];
  });
  scored.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  return scored.slice(0, k).map((x) => x[1]);
}
