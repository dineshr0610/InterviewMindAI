function auditAccessibility(root) {
  const nodes = [];
  const parent = new Map();
  const hidden = new Map();
  const byId = new Map();
  const labelsFor = new Map();
  const attr = (e, k) => (e.attrs && Object.prototype.hasOwnProperty.call(e.attrs, k) ? String(e.attrs[k]) : null);
  const walk = (e, par, parentHidden) => {
    const idx = nodes.length;
    nodes.push(e);
    parent.set(e, par);
    const h = parentHidden || attr(e, "hidden") !== null || attr(e, "aria-hidden") === "true";
    hidden.set(e, h);
    const id = attr(e, "id");
    if (id !== null && !byId.has(id)) byId.set(id, e);
    if (e.tag === "label" && attr(e, "for") !== null) {
      const f = attr(e, "for");
      if (!labelsFor.has(f)) labelsFor.set(f, []);
      labelsFor.get(f).push(e);
    }
    e.__idx = idx;
    for (const c of e.children || []) if (typeof c !== "string") walk(c, e, h);
  };
  walk(root, null, false);
  const norm = (s) => s.replace(/\s+/g, " ").trim();
  const isControl = (e) => (e.tag === "input" && !["hidden", "submit", "reset", "button"].includes(attr(e, "type"))) || e.tag === "select" || e.tag === "textarea";
  const contentRoles = ["button", "link", "heading", "tab", "menuitem", "option"];
  const allowsContent = (e) => e.tag === "button" || (e.tag === "a" && attr(e, "href") !== null) || /^h[1-6]$/.test(e.tag) ||
    e.tag === "summary" || e.tag === "label" || contentRoles.includes(attr(e, "role"));

  const fromContent = (e, inRef) => {
    const parts = [];
    for (const c of e.children || []) {
      if (typeof c === "string") { parts.push(c); continue; }
      if (!inRef && hidden.get(c)) continue;
      if (c.tag === "input" || c.tag === "select" || c.tag === "textarea") continue;
      parts.push(name(c, inRef, true));
    }
    return norm(parts.join(" "));
  };

  function name(e, inRef, content) {
    if (!inRef && hidden.get(e)) return "";
    const lb = attr(e, "aria-labelledby");
    if (!inRef && lb !== null) {
      const parts = lb.split(/\s+/).filter(Boolean).filter((id) => byId.has(id)).map((id) => name(byId.get(id), true, false)).filter(Boolean);
      const s = norm(parts.join(" "));
      if (s) return s;
    }
    const label = attr(e, "aria-label");
    if (label !== null && norm(label)) return norm(label);
    if (e.tag === "img" && attr(e, "alt") !== null) return norm(attr(e, "alt"));
    if (e.tag === "input" && ["submit", "reset", "button"].includes(attr(e, "type"))) {
      const v = attr(e, "value");
      if (v !== null) return norm(v);
      return { submit: "Submit", reset: "Reset", button: "" }[attr(e, "type")];
    }
    if (isControl(e)) {
      const parts = [];
      const id = attr(e, "id");
      if (id !== null && labelsFor.has(id)) for (const l of labelsFor.get(id)) parts.push(fromContent(l, inRef));
      for (let p = parent.get(e); p; p = parent.get(p)) if (p.tag === "label") { parts.push(fromContent(p, inRef)); break; }
      const s = norm(parts.join(" "));
      if (s) return s;
    }
    if (inRef || content || allowsContent(e)) {
      const s = fromContent(e, inRef);
      if (s) return s;
    }
    const t = attr(e, "title");
    return t !== null ? norm(t) : "";
  }

  const names = {};
  for (const [id, e] of byId) names[id] = name(e, false, false);

  const violations = [];
  const seen = new Set();
  let prevLevel = null;
  const focusable = (e) => {
    const disabled = attr(e, "disabled") !== null;
    const tab = attr(e, "tabindex");
    if (tab !== null && /^-?\d+$/.test(tab.trim()) && Number(tab) >= 0) return true;
    if (disabled) return false;
    if (e.tag === "a" && attr(e, "href") !== null) return true;
    if (e.tag === "button" || e.tag === "select" || e.tag === "textarea") return true;
    return e.tag === "input" && attr(e, "type") !== "hidden";
  };
  const subtreeFocusable = (e) => focusable(e) || (e.children || []).some((c) => typeof c !== "string" && subtreeFocusable(c));
  for (const e of nodes) {
    const i = e.__idx;
    const v = [];
    const vis = !hidden.get(e);
    const nm = () => name(e, false, false);
    if (e.tag === "img" && vis && attr(e, "alt") === null && nm() === "") v.push("image-alt@" + i);
    const isCtl = e.tag === "button" || (e.tag === "a" && attr(e, "href") !== null) || ["button", "link"].includes(attr(e, "role"));
    if (isCtl && vis && nm() === "") v.push("control-name@" + i);
    if (isControl(e) && vis && nm() === "") v.push("label@" + i);
    const lb = attr(e, "aria-labelledby");
    if (lb !== null) for (const id of lb.split(/\s+/).filter(Boolean)) if (!byId.has(id)) v.push("aria-ref@" + i + ":" + id);
    const id = attr(e, "id");
    if (id !== null) { if (seen.has(id)) v.push("duplicate-id@" + i + ":" + id); seen.add(id); }
    const hm = /^h([1-6])$/.exec(e.tag);
    if (hm && vis) {
      const level = Number(hm[1]);
      if (prevLevel !== null && level > prevLevel + 1) v.push("heading-order@" + i);
      prevLevel = level;
    }
    if (attr(e, "aria-hidden") === "true" && subtreeFocusable(e)) v.push("focusable-hidden@" + i);
    v.sort();
    violations.push(...v);
  }
  for (const e of nodes) delete e.__idx;
  return { names, violations };
}
