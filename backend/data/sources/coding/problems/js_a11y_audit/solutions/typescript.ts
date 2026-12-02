type El = { tag: string; attrs?: Record<string, string>; children?: Array<El | string> };

// independent approach: an explicit indexed record per element (no mutation of the input),
// iterative pre-order with a stack, and the audit rules expressed as a table of checks
function auditAccessibility(root: El): { names: Record<string, string>; violations: string[] } {
  type Rec = { el: El; index: number; parent: Rec | null; hidden: boolean; kids: Rec[] };
  const recs: Rec[] = [];
  const recOf = new Map<El, Rec>();
  const stack: Array<[El, Rec | null]> = [[root, null]];
  while (stack.length) {
    const [el, parent] = stack.pop()!;
    const a = el.attrs ?? {};
    const rec: Rec = { el, index: recs.length, parent, hidden: (parent?.hidden ?? false) || "hidden" in a || a["aria-hidden"] === "true", kids: [] };
    recs.push(rec);
    recOf.set(el, rec);
    if (parent) parent.kids.push(rec);
    const kids = (el.children ?? []).filter((c): c is El => typeof c !== "string");
    for (let i = kids.length - 1; i >= 0; i--) stack.push([kids[i], rec]);
  }
  const get = (r: Rec, k: string): string | undefined => {
    const a = r.el.attrs;
    return a !== undefined && Object.prototype.hasOwnProperty.call(a, k) ? `${a[k]}` : undefined;
  };
  const firstById = new Map<string, Rec>();
  for (const r of recs) {
    const id = get(r, "id");
    if (id !== undefined && !firstById.has(id)) firstById.set(id, r);
  }
  const clean = (s: string) => s.split(/\s+/).filter((w) => w.length > 0).join(" ");
  const BUTTONISH = new Set(["submit", "reset", "button"]);
  const formControl = (r: Rec) => {
    const t = r.el.tag;
    if (t === "select" || t === "textarea") return true;
    return t === "input" && !BUTTONISH.has(get(r, "type") ?? "") && get(r, "type") !== "hidden";
  };
  const CONTENT_ROLES = new Set(["button", "link", "heading", "tab", "menuitem", "option"]);
  const contentAllowed = (r: Rec) => {
    const t = r.el.tag;
    return t === "button" || t === "summary" || t === "label" || /^h[1-6]$/.test(t) || (t === "a" && get(r, "href") !== undefined) || CONTENT_ROLES.has(get(r, "role") ?? "");
  };

  const collect = (r: Rec, inRef: boolean): string => {
    const pieces: string[] = [];
    for (const child of r.el.children ?? []) {
      if (typeof child === "string") {
        pieces.push(child);
        continue;
      }
      const cr = recOf.get(child)!;
      if (cr.hidden && !inRef) continue;
      if (["input", "select", "textarea"].includes(child.tag)) continue;
      pieces.push(computeName(cr, inRef, true));
    }
    return clean(pieces.join(" "));
  };

  const computeName = (r: Rec, inRef: boolean, content: boolean): string => {
    if (r.hidden && !inRef) return "";
    if (!inRef) {
      const refs = get(r, "aria-labelledby");
      if (refs !== undefined) {
        const joined = clean(refs.split(/\s+/).map((id) => firstById.get(id)).filter((x): x is Rec => x !== undefined)
          .map((target) => computeName(target, true, false)).join(" "));
        if (joined) return joined;
      }
    }
    const aria = clean(get(r, "aria-label") ?? "");
    if (aria) return aria;
    const tag = r.el.tag;
    if (tag === "img" && get(r, "alt") !== undefined) return clean(get(r, "alt")!);
    const type = get(r, "type") ?? "";
    if (tag === "input" && BUTTONISH.has(type)) {
      const value = get(r, "value");
      if (value !== undefined) return clean(value);
      return type === "submit" ? "Submit" : type === "reset" ? "Reset" : "";
    }
    if (formControl(r)) {
      const texts: string[] = [];
      const id = get(r, "id");
      if (id !== undefined) {
        for (const l of recs) if (l.el.tag === "label" && get(l, "for") === id) texts.push(collect(l, inRef));
      }
      let p = r.parent;
      while (p !== null && p.el.tag !== "label") p = p.parent;
      if (p !== null) texts.push(collect(p, inRef));
      const s = clean(texts.join(" "));
      if (s) return s;
    }
    if (inRef || content || contentAllowed(r)) {
      const s = collect(r, inRef);
      if (s) return s;
    }
    return clean(get(r, "title") ?? "");
  };

  const names: Record<string, string> = {};
  for (const [id, r] of firstById) names[id] = computeName(r, false, false);

  const isFocusable = (r: Rec): boolean => {
    const ti = get(r, "tabindex");
    if (ti !== undefined && /^\s*-?\d+\s*$/.test(ti) && parseInt(ti, 10) >= 0) return true;
    if (get(r, "disabled") !== undefined) return false;
    const t = r.el.tag;
    if (t === "a") return get(r, "href") !== undefined;
    if (t === "input") return get(r, "type") !== "hidden";
    return t === "button" || t === "select" || t === "textarea";
  };
  const anyFocusable = (r: Rec): boolean => isFocusable(r) || r.kids.some(anyFocusable);

  const usedIds = new Set<string>();
  let lastHeading = 0;
  const checks: Array<(r: Rec) => string[]> = [
    (r) => (r.el.tag === "img" && !r.hidden && get(r, "alt") === undefined && computeName(r, false, false) === "" ? [`image-alt@${r.index}`] : []),
    (r) => {
      const ctl = r.el.tag === "button" || (r.el.tag === "a" && get(r, "href") !== undefined) || get(r, "role") === "button" || get(r, "role") === "link";
      return ctl && !r.hidden && computeName(r, false, false) === "" ? [`control-name@${r.index}`] : [];
    },
    (r) => (formControl(r) && !r.hidden && computeName(r, false, false) === "" ? [`label@${r.index}`] : []),
    (r) => (get(r, "aria-labelledby") ?? "").split(/\s+/).filter((id) => id && !firstById.has(id)).map((id) => `aria-ref@${r.index}:${id}`),
    (r) => {
      const id = get(r, "id");
      if (id === undefined) return [];
      const dup = usedIds.has(id);
      usedIds.add(id);
      return dup ? [`duplicate-id@${r.index}:${id}`] : [];
    },
    (r) => {
      const m = r.el.tag.match(/^h([1-6])$/);
      if (!m || r.hidden) return [];
      const lvl = +m[1];
      const bad = lastHeading !== 0 && lvl > lastHeading + 1;
      lastHeading = lvl;
      return bad ? [`heading-order@${r.index}`] : [];
    },
    (r) => (get(r, "aria-hidden") === "true" && anyFocusable(r) ? [`focusable-hidden@${r.index}`] : []),
  ];
  const violations: string[] = [];
  for (const r of recs) {
    const found: string[] = [];
    for (const c of checks) found.push(...c(r));
    found.sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
    violations.push(...found);
  }
  return { names, violations };
}
