function tenantDecisions(documents, requests) {
  const byId = new Map(documents.map((d) => [d[0], d]));
  const byTenant = new Map();
  for (const d of documents) { if (!byTenant.has(d[1])) byTenant.set(d[1], []); byTenant.get(d[1]).push(d); }
  for (const list of byTenant.values()) list.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  return requests.map(([user, userTenant, role, action, target, headerTenant]) => {
    if (headerTenant !== '' && headerTenant !== userTenant && !(role === 'support' && (action === 'read' || action === 'list'))) return '403 tenant';
    const tenant = headerTenant !== '' ? headerTenant : userTenant;
    const sees = (d) => d[1] === tenant && (role === 'admin' || role === 'support' || d[3] === 'shared' || d[2] === user);
    if (action === 'list') return '200 ' + (byTenant.get(tenant) || []).filter(sees).map((d) => d[0]).join(',');
    const d = byId.get(target);
    if (!d || !sees(d)) return '404';
    if (action === 'read') return '200';
    if (action === 'update') return role === 'admin' || (role === 'member' && d[2] === user) ? '200' : '403';
    return role === 'admin' ? '200' : '403';
  });
}
