function packContext(sources, texts, scores, budget) {
  const order = texts.map((_, i) => i).sort((a, b) => (scores[b] - scores[a]) || (a - b));
  const seen = new Set(), number = new Map(), lines = [];
  let left = budget;
  for (const i of order) {
    const toks = texts[i].split(/\s+/).filter((t) => t.length > 0);
    if (toks.length === 0) continue;
    const key = toks.map((t) => t.toLowerCase()).join(" ");
    if (seen.has(key)) continue;
    const isNew = !number.has(sources[i]);
    const cost = toks.length + 2 + (isNew ? 3 : 0);
    if (cost > left) continue;
    left -= cost;
    seen.add(key);
    if (isNew) number.set(sources[i], number.size + 1);
    lines.push("[" + number.get(sources[i]) + "] " + toks.join(" "));
  }
  for (const [s, n] of number) lines.push("Source [" + n + "]: " + s);
  return lines;
}
