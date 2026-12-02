function idempotencyEvents(lease, events) {
  const keys = new Map();
  const began = new Map();
  const out = [];
  for (const ev of events) {
    const t = Number(ev[0]), kind = ev[1], req = ev[2];
    if (kind === 'begin') {
      const key = ev[3], fp = ev[4];
      began.set(req, key);
      const s = keys.get(key);
      if (!s) { keys.set(key, { st: 'progress', owner: req, fp, until: t + lease }); out.push('claimed'); continue; }
      if (s.st === 'free') {
        // a released key starts over: the new request binds its own fingerprint
        Object.assign(s, { st: 'progress', owner: req, fp, until: t + lease });
        out.push('claimed');
      } else if (s.fp !== fp) out.push('422 mismatch');
      else if (s.st === 'completed') out.push('replay ' + s.status);
      else if (t < s.until) out.push('409 in progress');
      else { s.owner = req; s.until = t + lease; out.push('claimed takeover'); }
    } else {
      const status = Number(ev[3]);
      const s = keys.get(began.get(req));
      if (!s || s.st !== 'progress' || s.owner !== req) out.push('discarded');
      else if (status >= 500) { s.st = 'free'; s.owner = null; out.push('released'); }
      else { s.st = 'completed'; s.status = status; s.owner = null; out.push('stored ' + status); }
    }
  }
  return out;
}
