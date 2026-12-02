function renderTemplate(template, names, values) {
  const env = new Map();
  names.forEach((nm, k) => env.set(nm, values[k]));
  const isName = (s) => /^[A-Za-z_][A-Za-z0-9_]*$/.test(s);
  const trim = (s) => s.replace(/^ +| +$/g, "");
  let out = "";
  const missing = [];
  let i = 0;
  while (i < template.length) {
    if (template.startsWith("\\{{", i)) { out += "{{"; i += 3; continue; }
    if (template.startsWith("{{", i)) {
      const close = template.indexOf("}}", i + 2);
      if (close !== -1) {
        const inner = template.slice(i + 2, close);
        const bar = inner.indexOf("|");
        const name = trim(bar === -1 ? inner : inner.slice(0, bar));
        const def = bar === -1 ? null : trim(inner.slice(bar + 1));
        if (isName(name)) {
          if (env.has(name)) out += env.get(name);
          else if (def !== null) out += def;
          else if (!missing.includes(name)) missing.push(name);
          i = close + 2;
          continue;
        }
      }
      out += "{";
      i += 1;
      continue;
    }
    out += template[i];
    i += 1;
  }
  return missing.length ? "ERROR: missing variables: " + missing.join(", ") : out;
}
