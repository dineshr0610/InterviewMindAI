const crypto = require('crypto');

function tokenOps(keys, skew, ops) {
  const table = new Map(keys.map((k) => { const i = k.indexOf(':'); return [k.slice(0, i), k.slice(i + 1)]; }));
  const [firstKid] = table.keys();
  const sig = (secret, msg) => crypto.createHmac('sha256', Buffer.from(secret, 'utf8')).update(msg, 'utf8').digest('hex');
  const out = [];
  for (const op of ops) {
    const p = op.split(' ');
    if (p[0] === 'sign') {
      const now = BigInt(p[2]), ttl = BigInt(p[3]);
      const payload = Buffer.from(`${p[1]}|${now}|${now + ttl}`, 'utf8').toString('base64url');
      out.push(`${firstKid}.${payload}.${sig(table.get(firstKid), firstKid + '.' + payload)}`);
      continue;
    }
    const now = BigInt(p[2]);
    const segs = p[1].split('.');
    if (segs.length !== 3 || segs[0] === '' || !/^[A-Za-z0-9_-]+$/.test(segs[1]) || segs[1].length % 4 === 1 || !/^[0-9a-f]{64}$/.test(segs[2])) { out.push('malformed'); continue; }
    const [kid, payload, given] = segs;
    if (!table.has(kid)) { out.push('unknown key'); continue; }
    const expected = Buffer.from(sig(table.get(kid), kid + '.' + payload), 'utf8');
    if (!crypto.timingSafeEqual(expected, Buffer.from(given, 'utf8'))) { out.push('bad signature'); continue; }
    const bytes = Buffer.from(payload, 'base64url');
    const text = new TextDecoder('utf-8', { fatal: true });
    let claims;
    try { claims = text.decode(bytes); } catch (e) { out.push('malformed'); continue; }
    const f = claims.split('|');
    if (f.length !== 3 || f[0] === '' || !/^[0-9]+$/.test(f[1]) || !/^[0-9]+$/.test(f[2])) { out.push('malformed'); continue; }
    const iat = BigInt(f[1]), exp = BigInt(f[2]), sk = BigInt(skew);
    if (now >= exp + sk) out.push('expired');
    else if (iat > now + sk) out.push('not yet valid');
    else out.push('valid ' + f[0]);
  }
  return out;
}
