function keyMoves(before, after, vnodes, keys) {
  const enc = new TextEncoder();
  const fnv = (s) => {
    let h = 0x811c9dc5;
    for (const b of enc.encode(s)) h = Math.imul(h ^ b, 0x01000193) >>> 0;
    return h;
  };
  const cmpBytes = (a, b) => {
    const x = enc.encode(a), y = enc.encode(b);
    for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) return x[i] - y[i];
    return x.length - y.length;
  };
  const build = (nodes) => {
    const pts = [];
    for (const n of nodes) for (let i = 0; i < vnodes; i++) pts.push({ h: fnv(`${n}#${i}`), label: `${n}#${i}`, n });
    pts.sort((a, b) => (a.h - b.h) || cmpBytes(a.label, b.label));
    return pts;
  };
  const lookup = (pts, key) => {
    const h = fnv(key);
    let lo = 0, hi = pts.length; // first index with pts[i].h >= h
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (pts[mid].h >= h) hi = mid; else lo = mid + 1;
    }
    return pts[lo === pts.length ? 0 : lo].n;
  };
  const ringA = build(before), ringB = build(after);
  const uniq = [...new Set(keys)].sort(cmpBytes);
  const lines = [];
  for (const k of uniq) {
    const a = lookup(ringA, k), b = lookup(ringB, k);
    if (a !== b) lines.push(`${k}: ${a} -> ${b}`);
  }
  lines.push(`moved ${lines.length} of ${uniq.length}`);
  return lines;
}
