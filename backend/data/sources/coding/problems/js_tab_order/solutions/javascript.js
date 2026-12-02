function tabOrder(root, queries) {
  const attr = (e, k) => (e.attrs && Object.prototype.hasOwnProperty.call(e.attrs, k) ? String(e.attrs[k]) : null);
  const elements = [];
  const walk = (e, hiddenUp, disabledFs, ancestors) => {
    const hid = hiddenUp || attr(e, "hidden") !== null || attr(e, "inert") !== null;
    elements.push({ e, hidden: hid, disabledFs, ancestors });
    const fs = disabledFs || (e.tag === "fieldset" && attr(e, "disabled") !== null);
    const anc = ancestors.concat([e]);
    for (const c of e.children || []) if (typeof c !== "string") walk(c, hid, fs, anc);
  };
  walk(root, false, false, []);
  let modal = null;
  for (const x of elements) if (!x.hidden && attr(x.e, "role") === "dialog" && attr(x.e, "aria-modal") === "true") modal = x.e;
  const controls = ["button", "input", "select", "textarea"];
  const effectiveTab = (x) => {
    const e = x.e;
    if (x.hidden) return null;
    if (controls.includes(e.tag) && (attr(e, "disabled") !== null || x.disabledFs)) return null;
    if (modal && e !== modal && !x.ancestors.includes(modal)) return null;
    const t = attr(e, "tabindex");
    if (t !== null && /^\s*-?\d+\s*$/.test(t)) return parseInt(t.trim(), 10);
    const ce = attr(e, "contenteditable");
    const native = (e.tag === "a" && attr(e, "href") !== null) || e.tag === "button" || (e.tag === "input" && attr(e, "type") !== "hidden") ||
      e.tag === "select" || e.tag === "textarea" || e.tag === "summary" || ce === "" || ce === "true";
    return native ? 0 : null;
  };
  const cands = [];
  elements.forEach((x, pos) => {
    const t = effectiveTab(x);
    if (t !== null && t >= 0) cands.push({ e: x.e, t, pos });
  });
  const groups = new Map();
  for (const c of cands) {
    if (c.e.tag === "input" && attr(c.e, "type") === "radio" && attr(c.e, "name") !== null) {
      const n = attr(c.e, "name");
      if (!groups.has(n)) groups.set(n, []);
      groups.get(n).push(c);
    }
  }
  const drop = new Set();
  for (const list of groups.values()) {
    const rep = list.find((c) => attr(c.e, "checked") !== null) || list[0];
    for (const c of list) if (c !== rep) drop.add(c);
  }
  const kept = cands.filter((c) => !drop.has(c));
  const positive = kept.filter((c) => c.t > 0).sort((a, b) => a.t - b.t || a.pos - b.pos);
  const zero = kept.filter((c) => c.t === 0);
  const order = [...positive, ...zero].map((c) => attr(c.e, "id"));
  const out = ["order: " + order.join(",")];
  for (const q of queries) {
    const [dir, id] = q.split(" ");
    const i = order.indexOf(id);
    if (i < 0) { out.push(q + " -> none"); continue; }
    const j = dir === "next" ? (i + 1) % order.length : (i - 1 + order.length) % order.length;
    out.push(q + " -> " + order[j]);
  }
  return out;
}
