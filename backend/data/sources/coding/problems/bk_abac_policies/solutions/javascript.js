function decide(policies, requests) {
  const isRef = (t) => /^(subject|resource|env)\./.test(t);
  const num = (v) => /^[0-9]+$/.test(v);
  const parsed = policies.map((p) => {
    const [id, effect, actions, type, cond] = p.split('|');
    const clauses = cond === '' ? [] : cond.split(' and ').map((c) => {
      const a = c.indexOf(' '), b = c.indexOf(' ', a + 1);
      return { l: c.slice(0, a), op: c.slice(a + 1, b), r: c.slice(b + 1) };
    });
    return { id, effect, actions: actions.split(','), type, clauses };
  });
  const cmp = (x, y) => { const a = BigInt(x), b = BigInt(y); return a < b ? -1 : a > b ? 1 : 0; };
  const holds = (c, attrs) => {
    const left = isRef(c.l) ? attrs.get(c.l) : c.l;
    if (left === undefined) return false;
    if (c.op === 'in') return c.r.slice(1, -1).split(',').includes(left);
    const right = isRef(c.r) ? attrs.get(c.r) : c.r;
    if (right === undefined) return false;
    if (['<', '<=', '>', '>='].includes(c.op)) {
      if (!num(left) || !num(right)) return false;
      const d = cmp(left, right);
      return c.op === '<' ? d < 0 : c.op === '<=' ? d <= 0 : c.op === '>' ? d > 0 : d >= 0;
    }
    const eq = num(left) && num(right) ? cmp(left, right) === 0 : left === right;
    return c.op === '==' ? eq : !eq;
  };
  const byte = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  return requests.map(([action, type, text]) => {
    const attrs = new Map();
    for (const pair of text.split(';')) {
      if (!pair) continue;
      const i = pair.indexOf('=');
      attrs.set(pair.slice(0, i), pair.slice(i + 1));
    }
    const permit = [], deny = [];
    for (const p of parsed) {
      if (!(p.actions.includes('*') || p.actions.includes(action))) continue;
      if (p.type !== '*' && p.type !== type) continue;
      if (p.clauses.every((c) => holds(c, attrs))) (p.effect === 'deny' ? deny : permit).push(p.id);
    }
    if (deny.length) return 'deny ' + deny.sort(byte).join(',');
    if (permit.length) return 'permit ' + permit.sort(byte).join(',');
    return 'deny default';
  });
}
