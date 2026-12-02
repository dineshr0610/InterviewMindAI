function applySchedule(resources, parallelism) {
  const byAddr = new Map(resources.map((r) => [r.address, r]));
  const addrs = [...byAddr.keys()].sort();
  for (const a of addrs) {
    for (const d of [...(byAddr.get(a).depends_on || [])].sort()) {
      if (!byAddr.has(d)) return [`ERROR unknown dependency ${d} in ${a}`];
    }
  }
  // Kahn's algorithm for cycle detection.
  const indeg = new Map(addrs.map((a) => [a, (byAddr.get(a).depends_on || []).length]));
  const q = addrs.filter((a) => indeg.get(a) === 0);
  let seen = 0;
  while (q.length) {
    const a = q.pop();
    seen++;
    for (const b of addrs) {
      if ((byAddr.get(b).depends_on || []).includes(a)) {
        const left = indeg.get(b) - (byAddr.get(b).depends_on || []).filter((x) => x === a).length;
        indeg.set(b, left);
        if (left === 0) q.push(b);
      }
    }
  }
  if (seen !== addrs.length) return ["ERROR dependency cycle"];

  // Unit-step time simulation.
  const state = new Map(); // a -> "running" | "ok" | "failed" | "skipped"
  const start = new Map(), end = new Map();
  let active = 0;
  for (let t = 0; ; t++) {
    for (const a of addrs) {
      if (state.get(a) === "running" && end.get(a) === t) {
        state.set(a, byAddr.get(a).fails ? "failed" : "ok");
        active--;
      }
    }
    let again = true;
    while (again) {
      again = false;
      for (const a of addrs) {
        if (state.has(a)) continue;
        const deps = byAddr.get(a).depends_on || [];
        if (deps.some((d) => state.get(d) === "failed" || state.get(d) === "skipped")) { state.set(a, "skipped"); again = true; }
      }
    }
    for (const a of addrs) {
      if (active >= parallelism) break;
      if (state.has(a)) continue;
      const deps = byAddr.get(a).depends_on || [];
      if (deps.every((d) => state.get(d) === "ok")) {
        state.set(a, "running");
        start.set(a, t);
        end.set(a, t + byAddr.get(a).duration);
        active++;
      }
    }
    if (active === 0 && addrs.every((a) => state.has(a))) break;
  }
  const lines = [...start.keys()].sort((x, y) => start.get(x) - start.get(y) || (x < y ? -1 : 1))
    .map((a) => `${a} ${state.get(a) === "failed" ? "failed" : "created"} start=${start.get(a)} end=${end.get(a)}`);
  for (const a of addrs) if (state.get(a) === "skipped") lines.push(`${a} skipped`);
  const total = Math.max(0, ...[...end.values()]);
  const bad = addrs.some((a) => state.get(a) === "failed");
  lines.push(`${bad ? "Error" : "Apply complete"} after ${total}s`);
  return lines;
}
