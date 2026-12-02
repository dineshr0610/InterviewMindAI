function buildPlan(lines, target) {
  const stages = []; // {label, name, deps: Set}
  const index = {};  // lower-case name -> stage index
  for (let ln = 0; ln < lines.length; ln++) {
    const words = lines[ln].trim().split(/\s+/).filter((w) => w.length > 0);
    if (words.length === 0) continue;
    const kw = words[0].toUpperCase();
    if (kw === "FROM") {
      const rest = words.slice(1).filter((w) => w.slice(0, 2) !== "--");
      const alias = rest.length >= 3 && rest[1].toUpperCase() === "AS" ? rest[2].toLowerCase() : null;
      if (alias !== null && Object.prototype.hasOwnProperty.call(index, alias)) return ["ERROR line " + (ln + 1)];
      const deps = new Set();
      const base = rest[0].toLowerCase();
      if (Object.prototype.hasOwnProperty.call(index, base)) deps.add(index[base]);
      stages.push({ label: alias !== null ? alias : String(stages.length), deps });
      if (alias !== null) index[alias] = stages.length - 1;
      continue;
    }
    if (stages.length === 0) continue;
    const me = stages.length - 1;
    const sources = [];
    for (const w of words.slice(1)) {
      if (kw === "COPY" && w.slice(0, 7) === "--from=") sources.push(w.slice(7));
      if (kw === "RUN" && w.slice(0, 8) === "--mount=") {
        for (const opt of w.slice(8).split(",")) if (opt.slice(0, 5) === "from=") sources.push(opt.slice(5));
      }
    }
    for (const src of sources) {
      if (/^[0-9]+$/.test(src)) {
        const k = Number(src);
        if (k >= me) return ["ERROR line " + (ln + 1)];
        stages[me].deps.add(k);
      } else if (Object.prototype.hasOwnProperty.call(index, src.toLowerCase())) {
        const k = index[src.toLowerCase()];
        if (k === me) return ["ERROR line " + (ln + 1)];
        stages[me].deps.add(k);
      }
    }
  }
  if (stages.length === 0) return ["ERROR target"];
  let goal;
  if (target === "") goal = stages.length - 1;
  else if (Object.prototype.hasOwnProperty.call(index, target.toLowerCase())) goal = index[target.toLowerCase()];
  else return ["ERROR target"];
  const depth = new Map();
  const visit = (s) => {
    if (depth.has(s)) return depth.get(s);
    let d = 0;
    for (const p of stages[s].deps) d = Math.max(d, visit(p) + 1);
    depth.set(s, d);
    return d;
  };
  visit(goal);
  const levels = [];
  [...depth.keys()].sort((a, b) => a - b).forEach((s) => {
    const d = depth.get(s);
    while (levels.length <= d) levels.push([]);
    levels[d].push(stages[s].label);
  });
  return levels.map((l) => l.join(","));
}
