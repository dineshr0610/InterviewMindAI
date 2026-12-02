function countPatches(oldTree, newTree) {
  const counts = { replace: 0, text: 0, props: 0, insert: 0, remove: 0 };
  const diff = (a, b) => {
    const at = typeof a === "string", bt = typeof b === "string";
    if (at && bt) { if (a !== b) counts.text++; return; }
    if (at || bt || a.tag !== b.tag) { counts.replace++; return; }
    const pa = a.props || {}, pb = b.props || {};
    const keys = new Set([...Object.keys(pa), ...Object.keys(pb)]);
    for (const k of keys) {
      if (!(k in pa) || !(k in pb) || pa[k] !== pb[k]) counts.props++;
    }
    const ca = a.children || [], cb = b.children || [];
    const common = Math.min(ca.length, cb.length);
    for (let i = 0; i < common; i++) diff(ca[i], cb[i]);
    counts.insert += cb.length - common;
    counts.remove += ca.length - common;
  };
  diff(oldTree, newTree);
  return counts;
}
