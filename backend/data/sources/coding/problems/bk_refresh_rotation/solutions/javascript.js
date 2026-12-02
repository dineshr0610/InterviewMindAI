function refreshServer(ttl, maxLife, grace, ops) {
  const tokens = new Map();
  const families = [];
  let counter = 0;
  const out = [];
  const issue = (famId, t) => {
    const name = 'r' + (++counter);
    tokens.set(name, { fam: famId, issued: t, rotated: null, next: null });
    families[famId].current = name;
    return name;
  };
  for (const [kind, ts, arg] of ops) {
    const t = Number(ts);
    if (kind === 'login') {
      families.push({ user: arg, start: t, current: null, revoked: false });
      out.push(issue(families.length - 1, t));
    } else if (kind === 'refresh') {
      const tok = tokens.get(arg);
      if (!tok || families[tok.fam].revoked) { out.push('invalid'); continue; }
      const fam = families[tok.fam];
      if (tok.rotated !== null) {
        if (t - tok.rotated <= grace && tokens.get(tok.next).rotated === null) out.push(tok.next);
        else { fam.revoked = true; out.push('reuse detected'); }
        continue;
      }
      if (t >= tok.issued + ttl || t >= fam.start + maxLife) { out.push('expired'); continue; }
      tok.rotated = t;
      tok.next = issue(tok.fam, t);
      out.push(tok.next);
    } else if (kind === 'logout') {
      const tok = tokens.get(arg);
      const fam = tok && families[tok.fam];
      if (!fam || fam.revoked || fam.current !== arg) out.push('invalid');
      else { fam.revoked = true; out.push('ok'); }
    } else {
      let n = 0;
      for (const fam of families) {
        if (fam.user !== arg || fam.revoked) continue;
        const cur = tokens.get(fam.current);
        if (t < cur.issued + ttl && t < fam.start + maxLife) n++;
      }
      out.push(String(n));
    }
  }
  return out;
}
