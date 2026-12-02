function dedupRepresentatives(embeddings, threshold) {
  const units = embeddings.map((v) => {
    const n = Math.sqrt(v.reduce((s, x) => s + x * x, 0));
    return n > 0 ? v.map((x) => x / n) : null;
  });
  const kept = [];
  const rep = [];
  units.forEach((u, i) => {
    let best = -1, bestSim = null;
    if (u !== null) {
      for (const j of kept) {
        if (units[j] === null) continue;
        let s = 0;
        for (let k = 0; k < u.length; k++) s += u[k] * units[j][k];
        if (bestSim === null || s > bestSim) { best = j; bestSim = s; }
      }
    }
    if (bestSim !== null && bestSim >= threshold) rep.push(best);
    else { kept.push(i); rep.push(i); }
  });
  return rep;
}
