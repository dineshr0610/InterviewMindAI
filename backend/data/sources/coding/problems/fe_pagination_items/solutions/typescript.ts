function paginationItems(current: number, total: number, siblings: number): string[] {
  if (total <= 0) return [];
  const candidates: number[] = [1, total];
  for (let p = current - siblings; p <= current + siblings; p++) {
    if (p >= 1 && p <= total) candidates.push(p);
  }
  const pages = Array.from(new Set(candidates)).sort((a, b) => a - b);
  const out: string[] = [];
  for (let i = 0; i < pages.length; i++) {
    if (i > 0) {
      const gap = pages[i] - pages[i - 1];
      if (gap === 2) out.push(String(pages[i - 1] + 1));
      else if (gap > 2) out.push("...");
    }
    out.push(pages[i] === current ? `[${pages[i]}]` : String(pages[i]));
  }
  return out;
}
