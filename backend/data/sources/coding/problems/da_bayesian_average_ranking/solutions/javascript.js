function bayesianRanking(reviews, priorMeanTenths, priorWeight) {
  const stats = new Map();
  for (const [p, s] of reviews) {
    if (!stats.has(p)) stats.set(p, [0, 0]);
    stats.get(p)[0] += Number(s);
    stats.get(p)[1] += 1;
  }
  const num = (p) => priorWeight * priorMeanTenths + 10 * stats.get(p)[0];
  const den = (p) => priorWeight + stats.get(p)[1];
  return [...stats.keys()].sort((a, b) => {
    const l = num(a) * den(b), r = num(b) * den(a);
    if (l !== r) return l > r ? -1 : 1;
    return a < b ? -1 : a > b ? 1 : 0;
  });
}
