function selectHosts(inventory, patterns) {
  const groupHosts = new Map();   // group -> Set of direct hosts
  const groupKids = new Map();    // group -> array of child groups
  const allHosts = new Set();
  const ensure = (g) => { if (!groupHosts.has(g)) { groupHosts.set(g, new Set()); groupKids.set(g, []); } };
  ensure("all"); ensure("ungrouped");

  const expand = (p) => {
    const open = p.indexOf("["), close = p.indexOf("]", open + 1);
    if (open < 0 || close < 0) return [p];
    const parts = p.slice(open + 1, close).split(":");
    if (parts.length < 2 || parts.length > 3) return [p];
    const [a, b] = parts;
    const step = parts.length === 3 ? Number(parts[2]) : 1;
    if (parts.length === 3 && !/^[0-9]+$/.test(parts[2])) return [p];
    const head = p.slice(0, open), tail = p.slice(close + 1);
    const out = [];
    if (/^[0-9]+$/.test(a) && /^[0-9]+$/.test(b)) {
      const width = a.length > 1 && a[0] === "0" ? a.length : 0;
      for (let i = Number(a); i <= Number(b); i += step) out.push(head + String(i).padStart(width, "0") + tail);
      return out;
    }
    if (/^[a-z]$/.test(a) && /^[a-z]$/.test(b)) {
      for (let c = a.charCodeAt(0); c <= b.charCodeAt(0); c += step) out.push(head + String.fromCharCode(c) + tail);
      return out;
    }
    return [p];
  };

  let group = "ungrouped", mode = "hosts";
  for (const raw of inventory.split("\n")) {
    const line = raw.trim();
    if (line === "" || line[0] === "#" || line[0] === ";") continue;
    if (line[0] === "[" && line[line.length - 1] === "]") {
      const header = line.slice(1, -1);
      const colon = header.lastIndexOf(":");
      const suffix = colon >= 0 ? header.slice(colon + 1) : "";
      if (suffix === "children" || suffix === "vars") { group = header.slice(0, colon); mode = suffix; }
      else { group = header; mode = "hosts"; }
      ensure(group);
      continue;
    }
    const first = line.split(/\s+/)[0];
    if (mode === "hosts") {
      for (const h of expand(first)) { groupHosts.get(group).add(h); allHosts.add(h); }
    } else if (mode === "children") {
      ensure(first);
      groupKids.get(group).push(first);
    }
  }

  const memo = new Map();
  const closure = (g, stack = new Set()) => {
    if (memo.has(g)) return memo.get(g);
    const acc = new Set(groupHosts.get(g) || []);
    stack.add(g);
    for (const k of groupKids.get(g) || []) {
      if (stack.has(k)) continue;
      for (const h of closure(k, stack)) acc.add(h);
    }
    stack.delete(g);
    memo.set(g, acc);
    return acc;
  };
  const inSomeGroup = new Set();
  for (const g of groupHosts.keys()) {
    if (g === "all" || g === "ungrouped") continue;
    for (const h of closure(g)) inSomeGroup.add(h);
  }
  const globToRegex = (t) => new RegExp("^" + t.split("*").map((s) => s.replace(/[.+?^${}()|[\]\\]/g, "\\$&")).join(".*") + "$");

  const resolve = (term) => {
    if (term === "all" || term === "*") return new Set(allHosts);
    if (term === "ungrouped") return new Set([...allHosts].filter((h) => !inSomeGroup.has(h)));
    if (term.includes("*")) {
      const re = globToRegex(term);
      const out = new Set([...allHosts].filter((h) => re.test(h)));
      for (const g of groupHosts.keys()) {
        if (g !== "all" && g !== "ungrouped" && re.test(g)) for (const h of closure(g)) out.add(h);
      }
      return out;
    }
    if (groupHosts.has(term)) return new Set(closure(term));
    return allHosts.has(term) ? new Set([term]) : new Set();
  };

  return patterns.map((pattern) => {
    const terms = pattern.split(/[:,]/).filter((t) => t !== "");
    let result = new Set();
    const ands = [], nots = [];
    for (const t of terms) {
      if (t[0] === "&") ands.push(resolve(t.slice(1)));
      else if (t[0] === "!") nots.push(resolve(t.slice(1)));
      else for (const h of resolve(t)) result.add(h);
    }
    for (const s of ands) result = new Set([...result].filter((h) => s.has(h)));
    for (const s of nots) result = new Set([...result].filter((h) => !s.has(h)));
    return [...result].sort();
  });
}
