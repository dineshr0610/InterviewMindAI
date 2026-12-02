function ver(text) {
  const p = text.trim().split(".").map(Number);
  while (p.length < 3) p.push(0);
  return p;
}

function cmp(a, b) {
  for (let i = 0; i < 3; i++) if (a[i] !== b[i]) return a[i] - b[i];
  return 0;
}

function predicate(spec) {
  const s = spec.trim();
  if (s === "*") return () => true;
  const checks = s.split(",").map((raw) => {
    const c = raw.trim();
    if (c.startsWith(">=")) { const lo = ver(c.slice(2)); return (v) => cmp(v, lo) >= 0; }
    if (c.startsWith("<")) { const hi = ver(c.slice(1)); return (v) => cmp(v, hi) < 0; }
    if (c.startsWith("==")) { const eq = ver(c.slice(2)); return (v) => cmp(v, eq) === 0; }
    if (c.startsWith("^")) {
      const [x, y, z] = ver(c.slice(1));
      const hi = x > 0 ? [x + 1, 0, 0] : (y > 0 ? [0, y + 1, 0] : [0, 0, z + 1]);
      return (v) => cmp(v, [x, y, z]) >= 0 && cmp(v, hi) < 0;
    }
    throw new Error("bad clause " + c);
  });
  return (v) => checks.every((f) => f(v));
}

function resolve(index, requirements) {
  // iterative-deepening style search with an explicit undo log
  const chosen = new Map();
  const specs = new Map();
  for (const [name, spec] of Object.entries(requirements)) specs.set(name, [predicate(spec)]);

  function search() {
    const pending = [...specs.keys()].filter((n) => !chosen.has(n)).sort();
    if (pending.length === 0) return true;
    const name = pending[0];
    const versions = Object.keys(index[name] || {}).sort((a, b) => cmp(ver(b), ver(a)));
    for (const version of versions) {
      const v = ver(version);
      if (!specs.get(name).every((p) => p(v))) continue;
      const deps = index[name][version];
      const added = [];
      let ok = true;
      for (const [dep, spec] of Object.entries(deps)) {
        const pred = predicate(spec);
        const current = dep === name ? version : chosen.get(dep);
        if (current !== undefined && !pred(ver(current))) { ok = false; break; }
        if (!specs.has(dep)) { specs.set(dep, []); added.push([dep, true]); } else { added.push([dep, false]); }
        specs.get(dep).push(pred);
      }
      if (ok) {
        chosen.set(name, version);
        if (search()) return true;
        chosen.delete(name);
      }
      for (let i = added.length - 1; i >= 0; i--) {
        const [dep, created] = added[i];
        specs.get(dep).pop();
        if (created) specs.delete(dep);
      }
    }
    return false;
  }

  if (!search()) return ["conflict"];
  const names = [...chosen.keys()];
  const installed = new Set();
  const order = [];
  while (order.length < names.length) {
    const ready = names.filter((n) => !installed.has(n) &&
      Object.keys(index[n][chosen.get(n)]).every((d) => !chosen.has(d) || installed.has(d))).sort();
    if (ready.length === 0) break;
    installed.add(ready[0]);
    order.push(ready[0] + "==" + chosen.get(ready[0]));
  }
  return order;
}
