function retrievalMetrics(retrieved, relevant, gains, k) {
  const total = [0, 0, 0];
  let counted = 0;
  for (let q = 0; q < retrieved.length; q++) {
    const gain = new Map();
    relevant[q].forEach((id, j) => gain.set(id, gains[q][j]));
    const relCount = relevant[q].filter((id) => gain.get(id) > 0).length;
    if (relCount === 0) continue;
    counted++;
    const seen = new Set();
    let hits = 0, rr = 0, dcg = 0;
    const top = retrieved[q].slice(0, k);
    for (let i = 0; i < top.length; i++) {
      const id = top[i];
      if (seen.has(id)) continue;
      seen.add(id);
      const g = gain.get(id) || 0;
      if (g > 0) {
        hits++;
        if (rr === 0) rr = 1 / (i + 1);
        dcg += (2 ** g - 1) / Math.log2(i + 2);
      }
    }
    const ideal = gains[q].slice().sort((a, b) => b - a).slice(0, k);
    const idcg = ideal.reduce((s, g, i) => s + (2 ** g - 1) / Math.log2(i + 2), 0);
    total[0] += hits / relCount; total[1] += rr; total[2] += dcg / idcg;
  }
  return counted === 0 ? [0, 0, 0] : total.map((t) => t / counted);
}
