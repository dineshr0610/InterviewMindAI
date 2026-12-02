function listPage(records, query) {
  const params = new Map();
  for (const pair of query.split('&')) {
    if (pair === '') continue;
    const eq = pair.indexOf('=');
    const name = eq < 0 ? pair : pair.slice(0, eq), value = eq < 0 ? '' : pair.slice(eq + 1);
    if (!['status', 'sort', 'limit', 'offset'].includes(name) || params.has(name)) return ['400 bad parameter'];
    params.set(name, value);
  }
  const sort = params.has('sort') ? params.get('sort') : 'id';
  const desc = sort.startsWith('-');
  const field = desc ? sort.slice(1) : sort;
  if (!['id', 'created', 'title'].includes(field)) return ['400 bad sort'];
  const lim = params.has('limit') ? params.get('limit') : '20', off = params.has('offset') ? params.get('offset') : '0';
  if (!/^[0-9]+$/.test(lim) || !/^[0-9]+$/.test(off) || BigInt(lim) < 1n || BigInt(lim) > 100n) return ['400 bad paging'];
  const limit = Number(lim), offset = Number(BigInt(off) > 10n ** 15n ? 10n ** 15n : BigInt(off));
  let rows = records;
  if (params.has('status')) { const ok = new Set(params.get('status').split(',')); rows = rows.filter((r) => ok.has(r[1])); }
  const idx = field === 'id' ? 0 : field === 'created' ? 2 : 3;
  rows = rows.slice().sort((a, b) => {
    let c = 0;
    if (idx === 3) c = a[3] < b[3] ? -1 : a[3] > b[3] ? 1 : 0;
    else { const x = BigInt(a[idx]), y = BigInt(b[idx]); c = x < y ? -1 : x > y ? 1 : 0; }
    if (c !== 0) return desc ? -c : c;
    const x = BigInt(a[0]), y = BigInt(b[0]);
    return x < y ? -1 : x > y ? 1 : 0;
  });
  const page = rows.slice(offset, offset + limit);
  const link = (o) => (params.has('status') ? `status=${params.get('status')}&` : '') + `sort=${sort}&limit=${limit}&offset=${o}`;
  return [page.map((r) => r[0]).join(','), offset + limit < rows.length ? link(offset + limit) : 'null',
    offset > 0 ? link(Math.max(0, offset - limit)) : 'null'];
}
