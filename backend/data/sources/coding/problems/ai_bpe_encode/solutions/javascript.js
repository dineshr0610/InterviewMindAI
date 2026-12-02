function bpeEncode(text, merges, vocab) {
  const rank = new Map();
  merges.forEach((m, i) => { if (!rank.has(m)) rank.set(m, i); });
  const ids = new Map(vocab.map((s, i) => [s, i]));
  const unk = ids.get("<unk>");
  const words = text.split(/\s+/).filter((w) => w.length > 0);
  return words.map((word) => {
    let syms = [...word, "</w>"];
    for (;;) {
      let best = -1;
      for (let i = 0; i + 1 < syms.length; i++) {
        const r = rank.get(syms[i] + " " + syms[i + 1]);
        if (r !== undefined && (best < 0 || r < best)) best = r;
      }
      if (best < 0) break;
      const [a, b] = merges[best].split(" ");
      const next = [];
      for (let i = 0; i < syms.length; ) {
        if (i + 1 < syms.length && syms[i] === a && syms[i + 1] === b) { next.push(a + b); i += 2; }
        else { next.push(syms[i]); i += 1; }
      }
      syms = next;
    }
    return syms.map((s) => (ids.has(s) ? ids.get(s) : unk));
  });
}
