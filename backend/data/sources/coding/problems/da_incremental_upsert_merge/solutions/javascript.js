function applyChanges(target, changes) {
  const state = new Map();
  for (const [k, v, ts] of target) state.set(k, { v, ts, del: false });
  for (const [op, k, v, ts] of changes) {
    const cur = state.get(k);
    if (cur && ts <= cur.ts) continue;
    state.set(k, op === "delete" ? { v: "", ts, del: true } : { v, ts, del: false });
  }
  return [...state.entries()]
    .filter(([, s]) => !s.del)
    .sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .map(([k, s]) => [k, s.v, s.ts]);
}
