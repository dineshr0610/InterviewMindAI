function assignPartitions(strategy, topics, members) {
  const byte = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const tp = new Map(topics.map((t) => { const i = t.lastIndexOf(':'); return [t.slice(0, i), Number(t.slice(i + 1))]; }));
  const subs = new Map(members.map((m) => { const i = m.indexOf(':'); return [m.slice(0, i), new Set(m.slice(i + 1).split(',').filter(Boolean))]; }));
  const order = [...subs.keys()].sort(byte);
  const tnames = [...tp.keys()].sort(byte);
  const got = new Map(order.map((m) => [m, []]));
  const un = [];
  if (strategy === 'range') {
    for (const t of tnames) {
      const cs = order.filter((m) => subs.get(m).has(t));
      const p = tp.get(t);
      if (!cs.length) { for (let i = 0; i < p; i++) un.push([t, i]); continue; }
      const base = Math.floor(p / cs.length), extra = p % cs.length;
      let k = 0;
      cs.forEach((m, i) => { const n = base + (i < extra ? 1 : 0); for (let j = 0; j < n; j++) got.get(m).push([t, k++]); });
    }
  } else {
    let pos = 0;
    for (const t of tnames) {
      for (let k = 0; k < tp.get(t); k++) {
        let chosen = null;
        for (let s = 0; s < order.length; s++) {
          const m = order[(pos + s) % order.length];
          if (subs.get(m).has(t)) { chosen = m; pos = (pos + s + 1) % order.length; break; }
        }
        if (chosen === null) un.push([t, k]); else got.get(chosen).push([t, k]);
      }
    }
  }
  const fmt = (ps) => ps.slice().sort((a, b) => byte(a[0], b[0]) || a[1] - b[1]).map(([t, k]) => `${t}-${k}`).join(',') || '-';
  const out = order.map((m) => `${m}: ${fmt(got.get(m))}`);
  if (un.length) out.push('unassigned: ' + fmt(un));
  return out;
}
