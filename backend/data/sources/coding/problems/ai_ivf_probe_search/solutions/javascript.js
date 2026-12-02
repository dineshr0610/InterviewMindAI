function ivfSearch(centroids, docs, query, nprobe, k) {
  const d2 = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) { const t = a[i] - b[i]; s += t * t; } return s; };
  const buckets = centroids.map(() => []);
  docs.forEach((doc, i) => {
    let best = 0, bestD = Infinity;
    centroids.forEach((cen, c) => { const dist = d2(doc, cen); if (dist < bestD) { best = c; bestD = dist; } });
    buckets[best].push(i);
  });
  const order = centroids.map((cen, c) => [d2(query, cen), c]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cands = [];
  for (const [, c] of order.slice(0, nprobe)) for (const i of buckets[c]) cands.push([d2(query, docs[i]), i]);
  cands.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  return cands.slice(0, k).map((x) => x[1]);
}
