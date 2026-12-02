function corsDecisions(origins, methods, headers, credentials, maxAge, requests) {
  const split = (o) => {
    const m = /^([^:]*):\/\/([^:]*)(?::(.*))?$/.exec(o.toLowerCase());
    return m ? [m[1], m[2], m[3] === undefined ? '' : m[3]] : [o.toLowerCase(), '', ''];
  };
  const safeHeaders = new Set(['accept', 'accept-language', 'content-language', ...headers.map((h) => h.toLowerCase())]);
  const safeMethods = new Set(['GET', 'HEAD', 'POST', ...methods]);
  return requests.map(([method, origin, acrMethod, acrHeaders]) => {
    if (origin === '') return 'none';
    const [s, h, p] = split(origin);
    const exact = origins.some((e) => e !== '*' && !e.includes('://*.') && e.toLowerCase() === origin.toLowerCase());
    const wild = origins.some((e) => {
      if (!e.includes('://*.')) return false;
      const [es, eh, ep] = split(e);
      const suffix = eh.slice(1);
      return es === s && ep === p && h.length > suffix.length && h.slice(h.length - suffix.length) === suffix;
    });
    const star = origins.includes('*');
    if (!exact && !wild && !star) return 'denied';
    const allow = !exact && !wild && !credentials ? '*' : origin;
    const tail = credentials ? ' credentials' : '';
    if (method !== 'OPTIONS' || acrMethod === '') return `simple ${allow}${tail}`;
    const names = [];
    for (const raw of acrHeaders.split(',')) {
      const n = raw.replace(/^ +| +$/g, '').toLowerCase();
      if (n && !names.includes(n)) names.push(n);
    }
    if (!safeMethods.has(acrMethod) || names.some((n) => !safeHeaders.has(n))) return 'denied';
    return `preflight ${allow} ${acrMethod} ${names.length ? names.join(',') : '-'} ${maxAge}${tail}`;
  });
}
