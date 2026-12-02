function groupKfold(groups, k) {
  const sizes = new Map();
  for (const g of groups) sizes.set(g, (sizes.get(g) || 0) + 1);
  if (k < 2 || sizes.size < k) return [];
  const ids = [...sizes.keys()].sort((a, b) => sizes.get(b) - sizes.get(a) || (a < b ? -1 : a > b ? 1 : 0));
  const load = new Array(k).fill(0);
  const foldOf = new Map();
  for (const g of ids) {
    let best = 0;
    for (let f = 1; f < k; f++) if (load[f] < load[best]) best = f;
    foldOf.set(g, best);
    load[best] += sizes.get(g);
  }
  return groups.map((g) => foldOf.get(g));
}
