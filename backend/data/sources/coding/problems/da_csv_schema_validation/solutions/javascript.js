function isValid(kind, v) {
  if (kind === "int") return /^-?[0-9]+$/.test(v);
  if (kind === "decimal") return /^-?[0-9]+(\.[0-9]+)?$/.test(v);
  if (kind === "date") {
    if (!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(v)) return false;
    const y = Number(v.slice(0, 4)), m = Number(v.slice(5, 7)), d = Number(v.slice(8));
    if (y < 1 || m < 1 || m > 12 || d < 1) return false;
    const dim = [31, (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0 ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    return d <= dim[m - 1];
  }
  if (kind === "email") {
    if (v.includes(" ")) return false;
    const parts = v.split("@");
    if (parts.length !== 2) return false;
    const [local, domain] = parts;
    return local !== "" && domain.includes(".") && !domain.startsWith(".") && !domain.endsWith(".");
  }
  if (kind.startsWith("enum:")) return kind.slice(5).split("|").includes(v);
  return false;
}

function validateCsv(schema, rows) {
  const header = rows.length ? rows[0] : [];
  const errors = [];
  const seen = new Set();
  for (const c of header) {
    if (seen.has(c)) errors.push(`header: duplicate column ${c}`);
    seen.add(c);
  }
  const names = schema.map((s) => s[0]);
  for (const c of names) if (!seen.has(c)) errors.push(`header: missing column ${c}`);
  const reported = new Set();
  for (const c of header) {
    if (!names.includes(c) && !reported.has(c)) { errors.push(`header: unexpected column ${c}`); reported.add(c); }
  }
  if (errors.length) return errors;
  const pos = new Map(header.map((c, i) => [c, i]));
  for (let i = 1; i < rows.length; i++) {
    const line = i + 1, row = rows[i];
    if (row.length !== header.length) {
      errors.push(`line ${line}: expected ${header.length} fields, got ${row.length}`);
      continue;
    }
    for (const [col, kind, req] of schema) {
      const v = row[pos.get(col)];
      if (v === "") { if (req === "yes") errors.push(`line ${line}: ${col}: required`); }
      else if (!isValid(kind, v)) errors.push(`line ${line}: ${col}: invalid ${kind.startsWith("enum:") ? "enum" : kind}`);
    }
  }
  return errors;
}
