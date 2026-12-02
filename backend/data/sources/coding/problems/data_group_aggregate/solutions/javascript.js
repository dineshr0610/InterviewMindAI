function groupAggregate(rows, key, value) {
  const groups = new Map();
  for (const r of rows) {
    const g = r[key];
    if (g === null || g === undefined) continue;
    if (!groups.has(g)) groups.set(g, { count: 0, sum: 0, min: null, max: null });
    const a = groups.get(g);
    const v = r[value];
    if (v === null || v === undefined) continue;
    a.count += 1;
    a.sum += v;
    a.min = a.min === null ? v : Math.min(a.min, v);
    a.max = a.max === null ? v : Math.max(a.max, v);
  }
  const names = [...groups.keys()].sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
  return names.map((g) => {
    const a = groups.get(g);
    return { group: g, count: a.count, sum: a.sum, mean: a.count ? a.sum / a.count : null, min: a.min, max: a.max };
  });
}
