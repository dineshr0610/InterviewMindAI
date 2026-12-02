function knnPredict(trainPoints, trainLabels, queries, k) {
  return queries.map((q) => {
    const cand = trainPoints.map((p, i) => [p.reduce((s, v, j) => s + (v - q[j]) * (v - q[j]), 0), i]);
    cand.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
    const count = new Map(), dsum = new Map();
    for (const [d, i] of cand.slice(0, k)) {
      const lab = trainLabels[i];
      count.set(lab, (count.get(lab) || 0) + 1);
      dsum.set(lab, (dsum.get(lab) || 0) + d);
    }
    let best = null;
    for (const lab of count.keys()) {
      if (best === null || count.get(lab) > count.get(best) ||
          (count.get(lab) === count.get(best) && (dsum.get(lab) < dsum.get(best) ||
           (dsum.get(lab) === dsum.get(best) && lab < best)))) best = lab;
    }
    return best;
  });
}
