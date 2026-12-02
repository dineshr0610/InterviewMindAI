type Node = { id: string; kind: "component" | "provider" | "consumer"; memo?: boolean; context?: string; value?: unknown; children?: Node[] };
type Update = { type: "state"; id: string } | { type: "provider"; id: string; value: unknown };

// independent approach: iterative pre-order traversal with an explicit stack; providers are
// resolved through a parent-pointer walk instead of carrying a scope map
function analyzeContext(tree: Node, update: Update): { values: Record<string, unknown>; rerendered: string[] } {
  const parent = new Map<string, Node | null>();
  const order: Node[] = [];
  const stack: Array<[Node, Node | null]> = [[tree, null]];
  while (stack.length) {
    const [n, p] = stack.pop()!;
    parent.set(n.id, p);
    order.push(n);
    const kids = n.children ?? [];
    for (let i = kids.length - 1; i >= 0; i--) stack.push([kids[i], n]);
  }
  const byId = new Map(order.map((n) => [n.id, n] as [string, Node]));
  const effective = new Map<string, unknown>();
  let updatedProvider: string | null = null;
  if (update.type === "provider") {
    const target = byId.get(update.id);
    if (target !== undefined && target.kind === "provider") {
      const before = target.value;
      const primitive = (v: unknown) => v === null || typeof v !== "object";
      const same = primitive(before) && primitive(update.value) && Object.is(before, update.value);
      if (!same) {
        updatedProvider = target.id;
        effective.set(target.id, update.value);
      }
    }
  }
  const nearestProvider = (n: Node): Node | null => {
    let cur = parent.get(n.id) ?? null;
    while (cur !== null) {
      if (cur.kind === "provider" && cur.context === n.context) return cur;
      cur = parent.get(cur.id) ?? null;
    }
    return null;
  };
  const values: Record<string, unknown> = {};
  const rendered = new Set<string>();
  const rerendered: string[] = [];
  for (const n of order) {
    const p = parent.get(n.id) ?? null;
    let again = (update.type === "state" && update.id === n.id) || (p !== null && rendered.has(p.id) && n.memo !== true);
    if (n.kind === "consumer") {
      const prov = nearestProvider(n);
      values[n.id] = prov === null ? null : effective.has(prov.id) ? effective.get(prov.id) : prov.value;
      if (prov !== null && prov.id === updatedProvider) again = true;
    }
    if (again) {
      rendered.add(n.id);
      rerendered.push(n.id);
    }
  }
  return { values, rerendered };
}
