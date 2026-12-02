function sampleNextToken(logits, temperature, topK, topP, u) {
  const n = logits.length;
  if (temperature === 0) {
    let best = 0;
    for (let i = 1; i < n; i++) if (logits[i] > logits[best]) best = i;
    return [best, 1];
  }
  const scaled = logits.map((x) => x / temperature);
  const m = Math.max(...scaled);
  const e = scaled.map((x) => Math.exp(x - m));
  const z = e.reduce((a, b) => a + b, 0);
  let order = [...Array(n).keys()].sort((a, b) => (e[b] / z - e[a] / z) || (a - b));
  let probs = order.map((i) => e[i] / z);
  if (topK > 0) { order = order.slice(0, topK); probs = probs.slice(0, topK); }
  let s = probs.reduce((a, b) => a + b, 0);
  probs = probs.map((p) => p / s);
  let keep = 0, acc = 0;
  for (const p of probs) { keep++; acc += p; if (acc >= topP) break; }
  order = order.slice(0, keep); probs = probs.slice(0, keep);
  s = probs.reduce((a, b) => a + b, 0);
  acc = 0;
  for (let j = 0; j < keep; j++) { acc += probs[j] / s; if (acc > u) return [order[j], keep]; }
  return [order[keep - 1], keep];
}
