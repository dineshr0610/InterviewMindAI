function selectModelOneSe(complexities, foldScores) {
  const stats = foldScores.map((s) => {
    const k = s.length;
    const mean = s.reduce((a, b) => a + b, 0) / k;
    const se = k > 1 ? Math.sqrt(s.reduce((a, v) => a + (v - mean) * (v - mean), 0) / (k - 1) / k) : 0;
    return [mean, se];
  });
  let best = 0;
  stats.forEach(([m], i) => { if (m > stats[best][0]) best = i; });
  const threshold = stats[best][0] - stats[best][1];
  let pick = -1;
  stats.forEach(([m], i) => {
    if (m < threshold) return;
    if (pick === -1 || complexities[i] < complexities[pick] ||
        (complexities[i] === complexities[pick] && m > stats[pick][0])) pick = i;
  });
  return pick;
}
