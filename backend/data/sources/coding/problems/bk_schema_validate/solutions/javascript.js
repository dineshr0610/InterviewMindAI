function validatePayloads(schema, payloads) {
  const jtype = (v) => v === null ? 'null' : Array.isArray(v) ? 'array' : typeof v === 'object' ? 'object'
    : typeof v === 'boolean' ? 'boolean' : typeof v === 'number' ? 'number' : 'string';
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const byName = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const check = (s, v, path, errs) => {
    const t = jtype(v);
    if (has(s, 'type')) {
      const ok = s.type === 'integer' ? t === 'number' && Number.isInteger(v) : s.type === t;
      if (!ok) { errs.push(`${path}: type`); return; }
    }
    if (has(s, 'enum') && !s.enum.some((e) => jtype(e) === t && e === v)) errs.push(`${path}: enum`);
    if (t === 'object') {
      const props = s.properties || {};
      for (const name of s.required || []) if (!has(v, name)) errs.push(`${path}.${name}: required`);
      const names = Object.keys(v).sort(byName);
      if (s.additionalProperties === false) for (const n of names) if (!has(props, n)) errs.push(`${path}.${n}: additionalProperties`);
      for (const n of names) if (has(props, n)) check(props[n], v[n], `${path}.${n}`, errs);
    } else if (t === 'array') {
      if (has(s, 'minItems') && v.length < s.minItems) errs.push(`${path}: minItems`);
      if (has(s, 'maxItems') && v.length > s.maxItems) errs.push(`${path}: maxItems`);
      if (has(s, 'items')) v.forEach((item, i) => check(s.items, item, `${path}[${i}]`, errs));
    } else if (t === 'string') {
      const len = [...v].length;
      if (has(s, 'minLength') && len < s.minLength) errs.push(`${path}: minLength`);
      if (has(s, 'maxLength') && len > s.maxLength) errs.push(`${path}: maxLength`);
    } else if (t === 'number') {
      if (has(s, 'minimum') && v < s.minimum) errs.push(`${path}: minimum`);
      if (has(s, 'maximum') && v > s.maximum) errs.push(`${path}: maximum`);
    }
  };
  const root = JSON.parse(schema);
  return payloads.map((p) => {
    let v;
    try { v = JSON.parse(p); } catch (e) { return 'invalid json'; }
    const errs = [];
    check(root, v, '$', errs);
    return errs.length ? errs.join('; ') : 'ok';
  });
}
