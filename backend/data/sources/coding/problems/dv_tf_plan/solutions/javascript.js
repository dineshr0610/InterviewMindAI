function terraformPlan(config, state, schema) {
  const canon = (v) => {
    if (v === undefined || v === null) return "null";
    if (Array.isArray(v)) return "[" + v.map(canon).join(",") + "]";
    if (typeof v === "object") return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + canon(v[k])).join(",") + "}";
    return JSON.stringify(v);
  };
  const cfg = new Map(config.map((r) => [r.address, r]));
  const st = new Map(state.map((r) => [r.address, r.attrs]));
  const addrs = [...new Set([...cfg.keys(), ...st.keys()])].sort();
  const out = [];
  const counts = { add: 0, change: 0, destroy: 0 };
  for (const a of addrs) {
    const type = a.split(".")[0];
    const sch = schema[type] || {};
    const computed = new Set(sch.computed || []);
    const forceNew = new Set(sch.force_new || []);
    if (!st.has(a)) { out.push("+ " + a); counts.add++; continue; }
    if (!cfg.has(a)) { out.push("- " + a); counts.destroy++; continue; }
    const r = cfg.get(a);
    const want = r.attrs || {};
    const have = st.get(a);
    const lc = r.lifecycle || {};
    const ignore = new Set(lc.ignore_changes || []);
    const keys = [...new Set([...Object.keys(want), ...Object.keys(have)])].sort();
    const diff = keys.filter((k) => !ignore.has(k) && !(computed.has(k) && !(k in want)) && canon(want[k]) !== canon(have[k]));
    if (diff.length === 0) continue;
    const forcing = diff.filter((k) => forceNew.has(k));
    if (forcing.length > 0) {
      if (lc.prevent_destroy === true) return [`ERROR ${a} has lifecycle.prevent_destroy but the plan must replace it`];
      out.push(`${lc.create_before_destroy === true ? "+/-" : "-/+"} ${a} (forces replacement: ${forcing.join(", ")})`);
      counts.add++; counts.destroy++;
    } else {
      out.push(`~ ${a} (${diff.join(", ")})`);
      counts.change++;
    }
  }
  if (out.length === 0) return ["No changes."];
  out.push(`Plan: ${counts.add} to add, ${counts.change} to change, ${counts.destroy} to destroy.`);
  return out;
}
