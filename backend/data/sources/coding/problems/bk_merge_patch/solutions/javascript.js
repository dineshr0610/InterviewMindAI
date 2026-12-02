function applyRequests(resource, requests) {
  const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
  const merge = (target, patch) => {
    if (!isObj(patch)) return patch;
    const res = isObj(target) ? { ...target } : {};
    for (const [k, v] of Object.entries(patch)) {
      if (v === null) delete res[k];
      else res[k] = merge(Object.prototype.hasOwnProperty.call(res, k) ? res[k] : undefined, v);
    }
    return res;
  };
  const canon = (v) => {
    if (Array.isArray(v)) return '[' + v.map(canon).join(',') + ']';
    if (isObj(v)) return '{' + Object.keys(v).sort().map((k) => JSON.stringify(k) + ':' + canon(v[k])).join(',') + '}';
    return JSON.stringify(v);
  };
  let cur = JSON.parse(resource);
  const out = [];
  for (const req of requests) {
    const sp = req.indexOf(' ');
    const method = sp < 0 ? req : req.slice(0, sp), text = sp < 0 ? '' : req.slice(sp + 1);
    let body;
    try { body = JSON.parse(text); } catch (e) { out.push('400'); continue; }
    const cand = method === 'PUT' ? body : merge(cur, body);
    if (!isObj(cand)) { out.push('400'); continue; }
    if (!Object.prototype.hasOwnProperty.call(cand, 'id') || canon(cand.id) !== canon(cur.id)) { out.push('409'); continue; }
    cur = cand;
    out.push(canon(cur));
  }
  return out;
}
