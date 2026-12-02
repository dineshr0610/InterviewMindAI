function expandMatrix(matrix) {
  const dims = Object.keys(matrix).filter((k) => k !== "include" && k !== "exclude");
  // Iterative cartesian product (first key varies slowest).
  let rows = dims.length ? [[]] : [];
  for (const d of dims) {
    const next = [];
    for (const r of rows) for (const v of matrix[d]) next.push([...r, v]);
    rows = next;
  }
  let base = rows.map((vals) => {
    const o = {};
    dims.forEach((d, i) => { o[d] = vals[i]; });
    return o;
  });
  for (const ex of matrix.exclude || []) {
    base = base.filter((c) => !Object.keys(ex).every((k) => Object.prototype.hasOwnProperty.call(c, k) && c[k] === ex[k]));
  }
  const added = base.map(() => ({}));
  const created = [];
  for (const inc of matrix.include || []) {
    let used = false;
    base.forEach((c, i) => {
      const clash = Object.keys(inc).some((k) => Object.prototype.hasOwnProperty.call(c, k) && c[k] !== inc[k]);
      if (!clash) { Object.assign(added[i], inc); used = true; }
    });
    if (!used) created.push({ ...inc });
  }
  const render = (o) => Object.keys(o).sort().map((k) => `${k}=${String(o[k])}`).join(",");
  return base.map((c, i) => render({ ...added[i], ...c })).concat(created.map(render));
}
