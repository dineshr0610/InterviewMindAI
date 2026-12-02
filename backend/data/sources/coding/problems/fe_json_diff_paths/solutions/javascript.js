function jsonDiffPaths(left, right) {
  const kind = (v) => (v === null ? "null" : Array.isArray(v) ? "array" : typeof v);
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const out = [];
  const walk = (a, b, path) => {
    const ka = kind(a), kb = kind(b);
    if (ka !== kb) { out.push(path); return; }
    if (ka === "object") {
      const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
      for (const k of keys) {
        const child = path + "." + k;
        if (!has(a, k) || !has(b, k)) out.push(child);
        else walk(a[k], b[k], child);
      }
    } else if (ka === "array") {
      for (let i = 0; i < Math.max(a.length, b.length); i++) {
        const child = path + "[" + i + "]";
        if (i >= a.length || i >= b.length) out.push(child);
        else walk(a[i], b[i], child);
      }
    } else if (a !== b) {
      out.push(path);
    }
  };
  walk(left, right, "$");
  return out.sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
}
