function canChain(dominoes) {
  if (dominoes.length === 0) return true;
  const deg = new Map();
  const parent = new Map();
  const find = (x) => { while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); } return x; };
  for (const [a, b] of dominoes) {
    for (const v of [a, b]) { if (!parent.has(v)) parent.set(v, v); deg.set(v, (deg.get(v) || 0) + 1); }
    parent.set(find(a), find(b));
  }
  for (const d of deg.values()) if (d % 2 !== 0) return false;
  const roots = new Set([...parent.keys()].map(find));
  return roots.size === 1;
}
