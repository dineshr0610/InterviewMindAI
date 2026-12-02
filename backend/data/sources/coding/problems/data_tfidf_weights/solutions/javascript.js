function tfidfWeights(docs) {
  const tokenized = docs.map((d) => d.toLowerCase().match(/[a-z0-9]+/g) || []);
  const df = new Map();
  for (const toks of tokenized) for (const t of new Set(toks)) df.set(t, (df.get(t) || 0) + 1);
  const vocab = [...df.keys()].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  const n = docs.length;
  const idf = vocab.map((t) => Math.log((1 + n) / (1 + df.get(t))) + 1);
  return tokenized.map((toks) => {
    const counts = new Map();
    for (const t of toks) counts.set(t, (counts.get(t) || 0) + 1);
    return vocab.map((t, j) => (toks.length ? ((counts.get(t) || 0) / toks.length) * idf[j] : 0));
  });
}
