function wordpieceTokenize(text, vocab, maxChars) {
  const punct = new Set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~");
  const vs = new Set(vocab);
  const words = [];
  for (const piece of text.toLowerCase().split(/\s+/)) {
    let cur = "";
    for (const ch of piece) {
      if (punct.has(ch)) { if (cur) { words.push(cur); cur = ""; } words.push(ch); }
      else cur += ch;
    }
    if (cur) words.push(cur);
  }
  const out = [];
  for (const w of words) {
    if (w.length > maxChars) { out.push("[UNK]"); continue; }
    const pieces = [];
    let start = 0, bad = false;
    while (start < w.length) {
      let end = w.length, hit = null;
      for (; end > start; end--) {
        const sub = (start === 0 ? "" : "##") + w.slice(start, end);
        if (vs.has(sub)) { hit = sub; break; }
      }
      if (hit === null) { bad = true; break; }
      pieces.push(hit);
      start = end;
    }
    if (bad) out.push("[UNK]"); else out.push(...pieces);
  }
  return out;
}
