function promoteModel(versions, policy) {
  const parse = (v) => {
    const m = /^(\d+)\.(\d+)\.(\d+)(?:-(.+))?$/.exec(v);
    return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] === undefined ? null : m[4]];
  };
  const cmp = (a, b) => {
    const x = parse(a), y = parse(b);
    for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] - y[i];
    if (x[3] === y[3]) return 0;
    if (x[3] === null) return 1;
    if (y[3] === null) return -1;
    return x[3] < y[3] ? -1 : 1;
  };
  const metric = policy.primary_metric;
  const prod = versions.find((v) => v.stage === "production") || null;
  const rejected = [], ok = [];
  for (const v of versions) {
    if (v.stage !== "staging") continue;
    const val = v.metrics[metric], lat = v.metrics.latency_ms;
    let reason = null;
    if (!v.checks_passed) reason = "checks_failed";
    else if (val === undefined || lat === undefined) reason = "missing_metric";
    else if (lat > policy.max_latency_ms) reason = "latency";
    else if (prod && cmp(v.version, prod.version) <= 0) reason = "not_newer";
    else if (prod && prod.metrics[metric] !== undefined) {
      const base = prod.metrics[metric];
      const better = policy.higher_is_better ? val > base + policy.min_improvement : val < base - policy.min_improvement;
      if (!better) reason = "no_improvement";
    }
    if (reason) rejected.push([v.version, reason]); else ok.push(v);
  }
  let win = null;
  for (const v of ok) {
    if (win === null) { win = v; continue; }
    const a = v.metrics[metric], b = win.metrics[metric];
    const better = policy.higher_is_better ? a > b : a < b;
    if (better || (a === b && cmp(v.version, win.version) > 0)) win = v;
  }
  for (const v of ok) if (v !== win) rejected.push([v.version, "outranked"]);
  rejected.sort((p, q) => cmp(p[0], q[0]));
  return { promote: win ? win.version : null, archive: win && prod ? prod.version : null, rejected };
}
