type El = { tag: string; attrs?: Record<string, string>; children?: Array<El | string> };

// independent approach: two explicit passes with a parent map; buckets by tabindex value
function tabOrder(root: El, queries: string[]): string[] {
  const docOrder: El[] = [];
  const parentOf = new Map<El, El | null>();
  const visit = (e: El, p: El | null) => {
    docOrder.push(e);
    parentOf.set(e, p);
    for (const c of e.children ?? []) if (typeof c !== "string") visit(c, e);
  };
  visit(root, null);
  const has = (e: El, k: string) => e.attrs !== undefined && k in e.attrs;
  const val = (e: El, k: string) => (has(e, k) ? `${e.attrs![k]}` : undefined);
  const chain = (e: El): El[] => {
    const out: El[] = [];
    for (let cur: El | null = e; cur !== null; cur = parentOf.get(cur) ?? null) out.push(cur);
    return out;
  };
  const isHidden = (e: El) => chain(e).some((x) => has(x, "hidden") || has(x, "inert"));
  const dialogs = docOrder.filter((e) => val(e, "role") === "dialog" && val(e, "aria-modal") === "true" && !isHidden(e));
  const trap = dialogs.length > 0 ? dialogs[dialogs.length - 1] : null;
  const FORM = new Set(["button", "input", "select", "textarea"]);
  const disabled = (e: El) => FORM.has(e.tag) && (has(e, "disabled") || chain(e).slice(1).some((x) => x.tag === "fieldset" && has(x, "disabled")));
  const nativeFocusable = (e: El) => {
    switch (e.tag) {
      case "a": return has(e, "href");
      case "input": return val(e, "type") !== "hidden";
      case "button": case "select": case "textarea": case "summary": return true;
      default: {
        const ce = val(e, "contenteditable");
        return ce === "" || ce === "true";
      }
    }
  };
  const buckets = new Map<number, El[]>();
  for (const e of docOrder) {
    if (isHidden(e) || disabled(e)) continue;
    if (trap !== null && !chain(e).includes(trap)) continue;
    const raw = val(e, "tabindex");
    let ti: number | null = null;
    if (raw !== undefined && /^-?\d+$/.test(raw.trim())) ti = Number(raw.trim());
    else if (nativeFocusable(e)) ti = 0;
    if (ti === null || ti < 0) continue;
    if (!buckets.has(ti)) buckets.set(ti, []);
    buckets.get(ti)!.push(e);
  }
  const keys = [...buckets.keys()].filter((k) => k > 0).sort((a, b) => a - b);
  if (buckets.has(0)) keys.push(0);
  let sequence: El[] = [];
  for (const k of keys) sequence = sequence.concat(buckets.get(k)!);
  const eligibleRadios = new Map<string, El[]>();
  for (const e of docOrder) {
    if (e.tag !== "input" || val(e, "type") !== "radio" || !has(e, "name")) continue;
    if (!sequence.includes(e)) continue;
    const n = val(e, "name")!;
    eligibleRadios.set(n, [...(eligibleRadios.get(n) ?? []), e]);
  }
  const representative = new Map<string, El>();
  for (const [n, list] of eligibleRadios) representative.set(n, list.find((r) => has(r, "checked")) ?? list[0]);
  sequence = sequence.filter((e) => !(e.tag === "input" && val(e, "type") === "radio" && has(e, "name")) || representative.get(val(e, "name")!) === e);
  const ids = sequence.map((e) => val(e, "id") ?? "");
  const result = [`order: ${ids.join(",")}`];
  for (const q of queries) {
    const [dir, id] = q.split(" ");
    const at = ids.indexOf(id);
    if (at === -1) result.push(`${q} -> none`);
    else {
      const step = dir === "next" ? 1 : -1;
      result.push(`${q} -> ${ids[(at + step + ids.length) % ids.length]}`);
    }
  }
  return result;
}
