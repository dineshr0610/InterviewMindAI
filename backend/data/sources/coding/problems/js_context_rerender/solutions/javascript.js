function analyzeContext(tree, update) {
  let changedProvider = null;
  let newValue;
  if (update.type === "provider") {
    const find = (n) => (n.id === update.id ? n : (n.children || []).reduce((acc, c) => acc || find(c), null));
    const target = find(tree);
    if (target && target.kind === "provider") {
      const old = target.value;
      const isObj = (v) => v !== null && typeof v === "object";
      if (isObj(old) || isObj(update.value) || !Object.is(old, update.value)) {
        changedProvider = target.id;
        newValue = update.value;
      }
    }
  }
  const values = {};
  const rerendered = [];
  const walk = (n, scope, parentRendered) => {
    let rendered = false;
    if (update.type === "state" && n.id === update.id) rendered = true;
    if (parentRendered && !n.memo) rendered = true;
    let nextScope = scope;
    if (n.kind === "provider") {
      nextScope = { ...scope, [n.context]: { id: n.id, value: n.id === changedProvider ? newValue : n.value } };
    }
    if (n.kind === "consumer") {
      const p = scope[n.context];
      values[n.id] = p ? p.value : null;
      if (p && p.id === changedProvider) rendered = true;
    }
    if (rendered) rerendered.push(n.id);
    for (const c of n.children || []) walk(c, nextScope, rendered);
  };
  walk(tree, {}, false);
  return { values, rerendered };
}
