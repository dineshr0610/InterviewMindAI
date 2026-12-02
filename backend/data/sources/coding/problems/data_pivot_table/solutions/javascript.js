function pivotTable(records, index, columns, values) {
  const cells = new Map();
  const rowSet = new Set(), colSet = new Set();
  for (const r of records) {
    const i = r[index], c = r[columns];
    rowSet.add(i);
    colSet.add(c);
    const k = JSON.stringify([i, c]);
    cells.set(k, (cells.get(k) || 0) + r[values]);
  }
  const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const cols = [...colSet].sort(cmp);
  const rows = [...rowSet].sort(cmp).map((i) => [i, ...cols.map((c) => cells.get(JSON.stringify([i, c])) || 0)]);
  return { columns: cols, rows };
}
