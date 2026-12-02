function checkScopes(endpoints, requests) {
  const table = new Map();
  for (const e of endpoints) {
    const p = e.split(' ').filter(Boolean);
    table.set(p[0] + ' ' + p[1], p.slice(2));
  }
  const rank = { read: 1, write: 2, admin: 3 };
  return requests.map(([route, scopes, state]) => {
    if (!table.has(route)) return '404';
    if (state !== 'valid') return '401 invalid_token';
    const have = scopes.split(' ').filter(Boolean);
    if (have.includes('admin')) return '200';
    const grants = (req) => have.some((g) => {
      if (g === req) return true;
      const [gr, gl] = g.split(':'), [rr, rl] = req.split(':');
      return gl !== undefined && rl !== undefined && gr === rr && (rank[gl] || 0) > (rank[rl] || 0) && rank[rl] !== undefined;
    });
    const missing = table.get(route).filter((s) => !grants(s));
    return missing.length ? '403 insufficient_scope ' + missing.join(' ') : '200';
  });
}
