function paginationItems(current, total, siblings) {
  if (total <= 0) return [];
  const pages = new Set([1, total]);
  for (let p = Math.max(1, current - siblings); p <= Math.min(total, current + siblings); p++) pages.add(p);
  const ordered = [...pages].sort((a, b) => a - b);
  const out = [];
  let prev = null;
  for (const p of ordered) {
    if (prev !== null) {
      if (p - prev === 2) out.push(String(prev + 1));
      else if (p - prev > 2) out.push("...");
    }
    out.push(p === current ? "[" + p + "]" : String(p));
    prev = p;
  }
  return out;
}
