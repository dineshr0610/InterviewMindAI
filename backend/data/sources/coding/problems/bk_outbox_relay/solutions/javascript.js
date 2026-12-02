function outboxSimulation(ops) {
  const rows = new Map();
  let up = true, dups = 0;
  const applied = new Map();
  const out = [];
  for (const op of ops) {
    const kind = op[0];
    if (kind === 'insert') rows.set(Number(op[2]), { tx: op[1], agg: op[3], payload: op[4], state: 'pending' });
    else if (kind === 'commit') { for (const r of rows.values()) if (r.tx === op[1] && r.state === 'pending') r.state = 'committed'; }
    else if (kind === 'rollback') { for (const [s, r] of [...rows]) if (r.tx === op[1] && r.state === 'pending') rows.delete(s); }
    else if (kind === 'broker') up = op[1] === 'up';
    else {
      const limit = Number(op[1]);
      const blocked = new Set();
      const sent = [];
      let taken = 0;
      for (const seq of [...rows.keys()].sort((a, b) => a - b)) {
        const r = rows.get(seq);
        if (r.state === 'published') continue;
        if (r.state === 'pending' || blocked.has(r.agg) || taken >= limit) { blocked.add(r.agg); continue; }
        taken++;
        if (!up) { blocked.add(r.agg); continue; }
        sent.push(seq);
        const a = applied.get(r.agg);
        if (!a) applied.set(r.agg, { last: seq, list: [r.payload] });
        else if (seq > a.last) { a.last = seq; a.list.push(r.payload); }
        else dups++;
      }
      if (kind === 'poll') for (const s of sent) rows.get(s).state = 'published';
      out.push(`${kind} ${sent.length ? sent.join(',') : '-'}`);
    }
  }
  const aggs = [...applied.keys()].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  for (const g of aggs) out.push(`${g} ${applied.get(g).list.join(',')}`);
  out.push(`duplicates=${dups}`);
  return out;
}
