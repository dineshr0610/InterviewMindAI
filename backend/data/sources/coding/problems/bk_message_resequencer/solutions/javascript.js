function resequence(gapTimeout, arrivals) {
  const st = new Map(); // key -> {next, buf: Map, gap: number|null}
  const out = [];
  const get = (k) => { if (!st.has(k)) st.set(k, { next: 1, buf: new Map(), gap: null }); return st.get(k); };
  const drain = (k, s) => { while (s.buf.has(s.next)) { out.push(`deliver ${k} ${s.next} ${s.buf.get(s.next)}`); s.buf.delete(s.next); s.next++; } };
  const fire = (t) => {
    for (;;) {
      let best = null;
      for (const [k, s] of st) {
        if (s.gap === null || s.buf.size === 0) continue;
        const due = s.gap + gapTimeout;
        if (due > t) continue;
        if (best === null || due < best.due || (due === best.due && k < best.k)) best = { k, s, due };
      }
      if (best === null) return;
      const { k, s, due } = best;
      const low = Math.min(...s.buf.keys());
      out.push(`skip ${k} ${s.next}-${low - 1}`);
      s.next = low;
      drain(k, s);
      s.gap = s.buf.size ? due : null;
    }
  };
  for (const [ts, key, sq, payload] of arrivals) {
    const t = Number(ts), seq = Number(sq);
    fire(t);
    const s = get(key);
    if (seq < s.next || s.buf.has(seq)) out.push(`drop ${key} ${seq}`);
    else if (seq === s.next) {
      out.push(`deliver ${key} ${seq} ${payload}`);
      s.next++;
      drain(key, s);
      if (s.buf.size === 0) s.gap = null;
    } else {
      if (s.buf.size === 0) s.gap = t;
      s.buf.set(seq, payload);
    }
  }
  const keys = [...st.keys()].filter((k) => st.get(k).buf.size).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  for (const k of keys) out.push(`pending ${k} ${[...st.get(k).buf.keys()].sort((a, b) => a - b).join(',')}`);
  return out;
}
