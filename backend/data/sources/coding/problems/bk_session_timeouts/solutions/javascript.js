function sessionStore(idle, absolute, maxPerUser, ops) {
  const sessions = new Map();
  const byUser = new Map();
  let n = 0;
  const alive = (s, t) => !s.ended && t < s.login + absolute && t < s.last + idle;
  return ops.map(([kind, ts, arg]) => {
    const t = Number(ts);
    if (kind === 'login') {
      const sid = 's' + (++n);
      sessions.set(sid, { user: arg, login: t, last: t, ended: false });
      if (!byUser.has(arg)) byUser.set(arg, []);
      byUser.get(arg).push(sid);
      const live = byUser.get(arg).filter((x) => alive(sessions.get(x), t));
      if (live.length > maxPerUser) { sessions.get(live[0]).ended = true; return `${sid} evicted ${live[0]}`; }
      return sid;
    }
    if (kind === 'request') {
      const s = sessions.get(arg);
      if (!s || s.ended) return 'unknown';
      if (t >= s.login + absolute) { s.ended = true; return 'expired absolute'; }
      if (t >= s.last + idle) { s.ended = true; return 'expired idle'; }
      s.last = t;
      return 'ok';
    }
    if (kind === 'logout') {
      const s = sessions.get(arg);
      const ok = s !== undefined && alive(s, t);
      if (s) s.ended = true;
      return ok ? 'ok' : 'unknown';
    }
    let c = 0;
    for (const sid of byUser.get(arg) || []) { const s = sessions.get(sid); if (alive(s, t)) c++; s.ended = true; }
    return `ended ${c}`;
  });
}
