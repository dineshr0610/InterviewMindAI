function routeLookup(routes, destinations) {
  // Binary-trie free version: compare bit strings.
  const toBits = (s) => {
    const p = s.split(".");
    if (p.length !== 4 || p.some((x) => !/^\d+$/.test(x) || Number(x) > 255)) return null;
    return p.map((x) => Number(x).toString(2).padStart(8, "0")).join("");
  };
  const table = [];
  routes.forEach((line, idx) => {
    const t = line.trim().split(/\s+/).filter(Boolean);
    let type = "unicast";
    if (t[0] === "blackhole" || t[0] === "unreachable") type = t.shift();
    if (t.length === 0) return;
    const pfx = t.shift();
    let bits, len;
    if (pfx === "default") { bits = ""; len = 0; }
    else {
      const slash = pfx.indexOf("/");
      const addr = slash < 0 ? pfx : pfx.slice(0, slash);
      const lenText = slash < 0 ? "32" : pfx.slice(slash + 1);
      if (!/^\d+$/.test(lenText) || Number(lenText) > 32) return;
      len = Number(lenText);
      const all = toBits(addr);
      if (all === null) return;
      if (all.slice(len).includes("1")) return;
      bits = all.slice(0, len);
    }
    const opt = {};
    for (let i = 0; i + 1 < t.length; i += 2) opt[t[i]] = t[i + 1];
    if (type === "unicast" && opt.via === undefined && opt.dev === undefined) return;
    table.push({ bits, len, metric: opt.metric === undefined ? 0 : Number(opt.metric), idx, type, opt });
  });
  return destinations.map((d) => {
    const b = toBits(d);
    const hits = table.filter((r) => b.startsWith(r.bits));
    hits.sort((x, y) => y.len - x.len || x.metric - y.metric || x.idx - y.idx);
    const r = hits[0];
    if (!r || r.type === "unreachable") return d + " unreachable";
    if (r.type === "blackhole") return d + " blackhole";
    let s = d;
    if (r.opt.via !== undefined) s += " via " + r.opt.via;
    if (r.opt.dev !== undefined) s += " dev " + r.opt.dev;
    return s;
  });
}
