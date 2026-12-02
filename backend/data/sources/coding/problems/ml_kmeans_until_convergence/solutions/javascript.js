function kmeansFit(points, initCentroids, maxIter) {
  const sq = (a, b) => a.reduce((s, v, j) => s + (v - b[j]) * (v - b[j]), 0);
  const assign = (cents) => points.map((p) => {
    let best = 0;
    for (let c = 1; c < cents.length; c++) if (sq(p, cents[c]) < sq(p, cents[best])) best = c;
    return best;
  });
  let centroids = initCentroids.map((c) => c.slice());
  let labels = assign(centroids);
  let iterations = 0;
  while (iterations < maxIter) {
    centroids = centroids.map((cen, c) => {
      const members = points.filter((_, i) => labels[i] === c);
      if (members.length === 0) return cen;
      return cen.map((_, j) => members.reduce((s, p) => s + p[j], 0) / members.length);
    });
    iterations++;
    const next = assign(centroids);
    const same = next.every((v, i) => v === labels[i]);
    labels = next;
    if (same) break;
  }
  const inertia = points.reduce((s, p, i) => s + sq(p, centroids[labels[i]]), 0);
  return { centroids, labels, iterations, inertia };
}
