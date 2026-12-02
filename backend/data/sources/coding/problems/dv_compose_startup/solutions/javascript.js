function composeUp(services) {
  const names = Object.keys(services).sort();
  const deps = {};
  for (const n of names) {
    const d = services[n].depends_on || {};
    deps[n] = Array.isArray(d) ? Object.fromEntries(d.map((x) => [x, "service_started"])) : d;
  }
  for (const n of names) {
    for (const d of Object.keys(deps[n]).sort()) {
      if (!(d in services)) return ["ERROR unknown service " + d];
    }
  }
  // Kahn's algorithm: cycle detection + processing order.
  const indeg = {}, users = {};
  for (const n of names) { indeg[n] = 0; users[n] = []; }
  for (const n of names) for (const d of Object.keys(deps[n])) { indeg[n]++; users[d].push(n); }
  const queue = names.filter((n) => indeg[n] === 0);
  const order = [];
  while (queue.length) {
    const n = queue.shift();
    order.push(n);
    for (const u of users[n]) if (--indeg[u] === 0) queue.push(u);
  }
  if (order.length !== names.length) return ["ERROR cycle"];
  const start = {}, why = {};
  for (const n of order) {
    let t = 0, reason = null;
    for (const d of Object.keys(deps[n]).sort()) {
      const cond = deps[n][d];
      const s = services[d];
      let r = null, ready = 0;
      if (d in why) r = d + " failed to start";
      else if (cond === "service_started") ready = start[d];
      else if (cond === "service_healthy") {
        if (s.healthcheck === null || s.healthcheck === undefined) r = d + " has no healthcheck";
        else if (s.healthcheck.fails) r = d + " is unhealthy";
        else ready = start[d] + s.healthcheck.healthy_after;
      } else {
        if (s.exits_after === null || s.exits_after === undefined) r = d + " did not complete";
        else if ((s.exit_code || 0) !== 0) r = d + " exited with code " + s.exit_code;
        else ready = start[d] + s.exits_after;
      }
      if (r !== null) { reason = r; break; }
      t = Math.max(t, ready);
    }
    if (reason !== null) why[n] = reason; else start[n] = t;
  }
  const ok = Object.keys(start).sort((a, b) => start[a] - start[b] || (a < b ? -1 : a > b ? 1 : 0));
  const bad = Object.keys(why).sort();
  return ok.map((n) => `${n} started at ${start[n]}`).concat(bad.map((n) => `${n} failed: ${why[n]}`));
}
