function traceSummary(spans) {
  const byte = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const ids = new Set(spans.map((s) => s[0]));
  const sp = spans.map(([id, parent, svc, name, st, en]) => ({ id, parent, svc, name, st: Number(st), en: Number(en) }));
  const kids = new Map();
  const roots = [];
  for (const s of sp) {
    if (s.parent === '' || !ids.has(s.parent)) roots.push(s);
    else { if (!kids.has(s.parent)) kids.set(s.parent, []); kids.get(s.parent).push(s); }
  }
  const cmp = (a, b) => a.st - b.st || byte(a.id, b.id);
  roots.sort(cmp);
  for (const v of kids.values()) v.sort(cmp);
  const selfTime = (s) => {
    const iv = (kids.get(s.id) || []).map((c) => [Math.max(s.st, c.st), Math.min(s.en, c.en)]).filter(([x, y]) => x < y).sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    let covered = 0, cs = null, ce = null;
    for (const [x, y] of iv) {
      if (ce === null || x > ce) { if (ce !== null) covered += ce - cs; cs = x; ce = y; }
      else ce = Math.max(ce, y);
    }
    if (ce !== null) covered += ce - cs;
    return s.en - s.st - covered;
  };
  const out = [];
  const seen = new Set();
  const visit = (s, depth) => {
    seen.add(s.id);
    const tag = depth === 0 && s.parent !== '' ? ' (orphan)' : '';
    out.push(`${'  '.repeat(depth)}${s.svc}.${s.name} ${s.en - s.st}ms self=${selfTime(s)}ms${tag}`);
    for (const c of kids.get(s.id) || []) visit(c, depth + 1);
  };
  for (const r of roots) visit(r, 0);
  if (roots.length) {
    let root = roots[0];
    for (const r of roots) {
      const d = r.en - r.st, bd = root.en - root.st;
      if (d > bd || (d === bd && (r.st < root.st || (r.st === root.st && byte(r.id, root.id) < 0)))) root = r;
    }
    const path = [root];
    for (;;) {
      const ch = kids.get(path[path.length - 1].id);
      if (!ch || !ch.length) break;
      let best = ch[0];
      for (const c of ch) {
        if (c.en > best.en || (c.en === best.en && (c.en - c.st > best.en - best.st || (c.en - c.st === best.en - best.st && byte(c.id, best.id) < 0)))) best = c;
      }
      path.push(best);
    }
    out.push('critical: ' + path.map((s) => `${s.svc}.${s.name}`).join(' > '));
  } else out.push('critical: -');
  const lost = sp.filter((s) => !seen.has(s.id)).map((s) => s.id).sort(byte);
  if (lost.length) out.push('unreachable: ' + lost.join(','));
  return out;
}
