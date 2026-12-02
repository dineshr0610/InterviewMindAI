function fitOneHot(trainValues, testValues, minFrequency, handleUnknown) {
  const counts = new Map();
  for (const v of trainValues) counts.set(v, (counts.get(v) || 0) + 1);
  const frequent = [...counts.keys()].filter((c) => counts.get(c) >= minFrequency).sort();
  const anyInfrequent = [...counts.values()].some((k) => k < minFrequency);
  const columns = frequent.slice();
  const extra = anyInfrequent || handleUnknown === "infrequent";
  if (extra) columns.push("__infrequent__");
  const rows = [];
  for (const v of testValues) {
    const row = new Array(columns.length).fill(0);
    const pos = frequent.indexOf(v);
    if (pos >= 0) row[pos] = 1;
    else if (counts.has(v)) row[columns.length - 1] = 1;
    else if (handleUnknown === "infrequent") row[columns.length - 1] = 1;
    else if (handleUnknown === "error") return { error: "unknown category: " + v };
    rows.push(row);
  }
  return { columns, rows };
}
