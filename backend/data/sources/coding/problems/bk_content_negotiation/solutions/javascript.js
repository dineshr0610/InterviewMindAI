function negotiate(available, headers) {
  const qRe = /^(0(\.\d{0,3})?|1(\.0{0,3})?)$/;
  const trim = (s) => s.replace(/^[ \t]+|[ \t]+$/g, '');
  const parse = (h) => {
    const res = [];
    for (const part of h.split(',')) {
      const pieces = part.split(';');
      const mt = trim(pieces[0]).toLowerCase();
      const sl = mt.split('/');
      if (sl.length !== 2 || !sl[0] || !sl[1] || /[ \t]/.test(mt) || (sl[0] === '*' && sl[1] !== '*')) continue;
      let q = 1000, ok = true;
      for (const p of pieces.slice(1)) {
        const eq = p.indexOf('=');
        if (eq < 0) continue;
        if (trim(p.slice(0, eq)).toLowerCase() !== 'q') continue;
        const v = trim(p.slice(eq + 1));
        if (!qRe.test(v)) { ok = false; break; }
        const [w, f = ''] = v.split('.');
        q = Number(w) * 1000 + Number((f + '000').slice(0, 3));
      }
      if (ok) res.push({ t: sl[0], s: sl[1], q });
    }
    return res.length ? res : [{ t: '*', s: '*', q: 1000 }];
  };
  return headers.map((h) => {
    const ranges = parse(h);
    let best = '406', bestQ = 0;
    for (const media of available) {
      const [t, s] = media.toLowerCase().split('/');
      let spec = -1, q = 0;
      for (const r of ranges) {
        const level = r.t === t && r.s === s ? 2 : r.t === t && r.s === '*' ? 1 : r.t === '*' ? 0 : -1;
        if (level > spec) { spec = level; q = r.q; }
      }
      if (q > bestQ) { bestQ = q; best = media; }
    }
    return best;
  });
}
