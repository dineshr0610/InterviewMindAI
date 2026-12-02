function hybridFuse(lexical, semantic, alpha, k) {
  const normalise = (pairs) => {
    const best = new Map();
    for (const [id, score] of pairs) if (!best.has(id) || score > best.get(id)) best.set(id, score);
    const out = new Map();
    if (best.size === 0) return out;
    const vals = [...best.values()];
    const lo = Math.min(...vals), hi = Math.max(...vals);
    for (const [id, s] of best) out.set(id, hi === lo ? 1 : (s - lo) / (hi - lo));
    return out;
  };
  const lex = normalise(lexical), sem = normalise(semantic);
  const ids = [...new Set([...lex.keys(), ...sem.keys()])];
  const fused = new Map(ids.map((id) => [id, alpha * (sem.get(id) ?? 0) + (1 - alpha) * (lex.get(id) ?? 0)]));
  ids.sort((a, b) => fused.get(b) - fused.get(a) || (a < b ? -1 : a > b ? 1 : 0));
  return ids.slice(0, k);
}
