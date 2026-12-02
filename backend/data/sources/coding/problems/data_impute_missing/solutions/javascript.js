function imputeMissing(rows, strategies) {
  const fill = {};
  for (const [col, how] of Object.entries(strategies)) {
    const vals = rows.map((r) => r[col]).filter((v) => v !== null && v !== undefined);
    if (vals.length === 0) { fill[col] = null; continue; }
    if (how === "median") {
      const s = [...vals].sort((a, b) => a - b);
      const m = Math.floor(s.length / 2);
      fill[col] = s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
    } else {
      const counts = new Map();   // insertion order = first appearance
      for (const v of vals) counts.set(v, (counts.get(v) || 0) + 1);
      let best = null, bestCount = -1;
      for (const [v, c] of counts) if (c > bestCount) { best = v; bestCount = c; }
      fill[col] = best;
    }
  }
  return rows.map((r) => {
    const copy = { ...r };
    for (const col of Object.keys(fill)) if (col in copy && copy[col] === null) copy[col] = fill[col];
    return copy;
  });
}
