function groupCounts(rows) {
  const counts = {};
  for (const row of rows) {
    const key = row[0];
    counts[key] = Object.prototype.hasOwnProperty.call(counts, key) ? counts[key] + 1 : 1;
  }
  return counts;
}
