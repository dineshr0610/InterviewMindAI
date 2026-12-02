function runWorkflow(jobs, runners) {
  const names = jobs.map((j) => j.name);
  const J = Object.fromEntries(jobs.map((j) => [j.name, j]));
  for (const n of names) for (const d of J[n].needs || []) if (!(d in J)) return [`ERROR ${n} needs unknown job ${d}`];
  // Cycle detection by repeated peeling.
  const remaining = new Set(names);
  let peeled = true;
  while (peeled) {
    peeled = false;
    for (const n of [...remaining]) {
      if ((J[n].needs || []).every((d) => !remaining.has(d))) { remaining.delete(n); peeled = true; }
    }
  }
  if (remaining.size) return ["ERROR cycle"];
  const ancestorFailed = (n, res) => {
    const stack = [...(J[n].needs || [])], seen = new Set();
    while (stack.length) {
      const a = stack.pop();
      if (seen.has(a)) continue;
      seen.add(a);
      if (res[a] === "failure") return true;
      stack.push(...(J[a].needs || []));
    }
    return false;
  };
  const res = {}, st = {}, en = {}, cacheHit = {};
  const saved = new Set();
  const pending = [];          // {ready, idx, name}
  const decided = new Set();
  let busy = 0;
  for (let t = 0; Object.keys(res).length < names.length; t++) {
    for (const n of names) {
      if (en[n] === t && res[n] === undefined && st[n] !== undefined) {
        res[n] = J[n].result;
        busy--;
        if (J[n].cache && res[n] === "success") saved.add(J[n].cache.key);
      }
    }
    for (let changed = true; changed;) {
      changed = false;
      names.forEach((n, idx) => {
        if (decided.has(n)) return;
        const needs = J[n].needs || [];
        if (!needs.every((d) => res[d] !== undefined)) return;
        decided.add(n);
        changed = true;
        const cond = J[n].if || "success()";
        const run = cond === "always()" ? true : cond === "failure()" ? ancestorFailed(n, res) : needs.every((d) => res[d] === "success");
        if (run) pending.push({ ready: t, idx, name: n });
        else res[n] = "skipped";
      });
    }
    pending.sort((a, b) => a.ready - b.ready || a.idx - b.idx);
    while (pending.length && busy < runners) {
      const { name } = pending.shift();
      const c = J[name].cache;
      cacheHit[name] = !!(c && saved.has(c.key));
      st[name] = t;
      en[name] = t + (cacheHit[name] ? c.cached_duration : J[name].duration);
      busy++;
    }
  }
  const out = names.map((n) => res[n] === "skipped" ? `${n} skipped`
    : `${n} ${res[n]} start=${st[n]} end=${en[n]}${cacheHit[n] ? " cache-hit" : ""}`);
  out.push("workflow " + (names.some((n) => res[n] === "failure") ? "failure" : "success"));
  return out;
}
