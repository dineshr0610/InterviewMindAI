function bigramPerplexity(train, test, k) {
  const words = (s) => s.toLowerCase().split(/\s+/).filter((t) => t.length > 0);
  const seen = new Set();
  const big = new Map(), hist = new Map();
  for (const s of train) {
    const toks = words(s);
    toks.forEach((t) => seen.add(t));
    const w = ["<s>", ...toks, "</s>"];
    for (let i = 0; i + 1 < w.length; i++) {
      const key = w[i] + "\u0000" + w[i + 1];
      big.set(key, (big.get(key) || 0) + 1);
      hist.set(w[i], (hist.get(w[i]) || 0) + 1);
    }
  }
  const v = seen.size + 2;
  let total = 0, n = 0;
  for (const s of test) {
    const w = ["<s>", ...words(s).map((t) => (seen.has(t) ? t : "<unk>")), "</s>"];
    for (let i = 0; i + 1 < w.length; i++) {
      const c = big.get(w[i] + "\u0000" + w[i + 1]) || 0;
      total += Math.log((c + k) / ((hist.get(w[i]) || 0) + k * v));
      n++;
    }
  }
  return Math.exp(-total / n);
}
