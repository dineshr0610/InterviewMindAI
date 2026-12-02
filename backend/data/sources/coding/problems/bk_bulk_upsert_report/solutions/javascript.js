function batchUpsert(existing, items, mode) {
  const table = new Map(existing.map(([s, n, p, k]) => [s, { name: n, price: Number(p), stock: Number(k) }]));
  const seen = new Set();
  const results = [];
  const numOk = (v) => /^[0-9]+$/.test(v) && (v.length < 10 || (v.length >= 10 && BigInt(v) <= 1000000000n));
  items.forEach(([sku, name, price, stock], i) => {
    if (sku !== '' && seen.has(sku)) { results.push({ i, out: 'error:sku:duplicate' }); return; }
    if (sku === '') { results.push({ i, out: 'error:sku:required' }); return; }
    seen.add(sku);
    if (!/^[A-Z0-9-]{3,20}$/.test(sku)) { results.push({ i, out: 'error:sku:invalid' }); return; }
    const cur = table.get(sku);
    const isNew = cur === undefined;
    const row = isNew ? { name: null, price: null, stock: null } : { ...cur };
    for (const [field, raw] of [['name', name], ['price', price], ['stock', stock]]) {
      if (raw === '') {
        if (isNew) { results.push({ i, out: `error:${field}:required` }); return; }
        continue;
      }
      if (field === 'name') {
        const v = raw.replace(/^ +| +$/g, '');
        if (v.length < 1 || v.length > 40) { results.push({ i, out: 'error:name:invalid' }); return; }
        row.name = v;
      } else {
        if (!numOk(raw)) { results.push({ i, out: `error:${field}:invalid` }); return; }
        row[field] = Number(raw);
      }
    }
    let out = 'created';
    if (!isNew) out = row.name === cur.name && row.price === cur.price && row.stock === cur.stock ? 'unchanged' : 'updated';
    results.push({ i, out, sku, row });
  });
  const anyFailed = results.some((r) => !r.row);
  const counts = { created: 0, updated: 0, unchanged: 0, skipped: 0, failed: 0 };
  const lines = [];
  for (const r of results) {
    let out = r.out;
    if (!r.row) counts.failed++;
    else if (mode === 'atomic' && anyFailed) { out = 'skipped'; counts.skipped++; }
    else { counts[out]++; table.set(r.sku, r.row); }
    lines.push(`${r.i}:${out}`);
  }
  lines.push(`created=${counts.created} updated=${counts.updated} unchanged=${counts.unchanged} skipped=${counts.skipped} failed=${counts.failed}`);
  const skus = [...table.keys()].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  for (const s of skus) { const r = table.get(s); lines.push(`${s}|${r.name}|${r.price}|${r.stock}`); }
  return lines;
}
