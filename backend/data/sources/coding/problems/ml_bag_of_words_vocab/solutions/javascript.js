function bagOfWords(trainDocs, testDocs, minDf, maxDfRatio, maxFeatures) {
  const tokens = (s) => {
    const out = [];
    let cur = "";
    for (const ch of s.toLowerCase() + " ") {
      if ((ch >= "a" && ch <= "z") || (ch >= "0" && ch <= "9")) cur += ch;
      else { if (cur.length >= 2) out.push(cur); cur = ""; }
    }
    return out;
  };
  const df = new Map(), total = new Map();
  for (const d of trainDocs) {
    const toks = tokens(d);
    for (const t of toks) total.set(t, (total.get(t) || 0) + 1);
    for (const t of new Set(toks)) df.set(t, (df.get(t) || 0) + 1);
  }
  let terms = [...df.keys()].filter((t) => df.get(t) >= minDf && df.get(t) <= maxDfRatio * trainDocs.length);
  if (maxFeatures > 0 && terms.length > maxFeatures) {
    terms.sort((a, b) => total.get(b) - total.get(a) || (a < b ? -1 : 1));
    terms = terms.slice(0, maxFeatures);
  }
  const vocab = terms.sort();
  const matrix = testDocs.map((d) => {
    const row = new Array(vocab.length).fill(0);
    for (const t of tokens(d)) { const j = vocab.indexOf(t); if (j >= 0) row[j]++; }
    return row;
  });
  return { vocabulary: vocab, matrix };
}
