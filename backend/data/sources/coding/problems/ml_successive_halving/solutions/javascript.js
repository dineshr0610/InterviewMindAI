function successiveHalving(minResource, maxResource, eta, scores) {
  const resources = [];
  for (let r = minResource; r <= maxResource; r *= eta) resources.push(r);
  let alive = scores.map((_, i) => i);
  const rungs = [];
  let total = 0;
  for (let k = 0; ; k++) {
    alive.sort((a, b) => a - b);
    rungs.push({ resource: resources[k], configs: alive.slice() });
    total += resources[k] * alive.length;
    const ranked = alive.slice().sort((a, b) => scores[b][k] - scores[a][k] || a - b);
    if (k === resources.length - 1 || alive.length === 1) return { rungs, winner: ranked[0], total_resource: total };
    alive = ranked.slice(0, Math.max(1, Math.floor(alive.length / eta)));
  }
}
