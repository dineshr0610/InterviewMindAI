function validateForm(values, rules) {
  const get = (f) => (Object.prototype.hasOwnProperty.call(values, f) ? values[f] : "").trim();
  const isEmail = (v) => {
    if (/\s/.test(v)) return false;
    const parts = v.split("@");
    if (parts.length !== 2) return false;
    const [local, domain] = parts;
    return local.length > 0 && domain.includes(".") && !domain.startsWith(".") && !domain.endsWith(".") && !domain.includes("..");
  };
  const checks = {
    min: (v, arg) => v.length >= Number(arg),
    max: (v, arg) => v.length <= Number(arg),
    email: (v) => isEmail(v),
    numeric: (v) => /^-?[0-9]+$/.test(v),
    match: (v, arg) => v === get(arg),
  };
  const errors = {};
  for (const field of Object.keys(rules)) {
    const value = get(field);
    if (value === "") {
      if (rules[field].includes("required")) errors[field] = "required";
      continue;
    }
    for (const rule of rules[field]) {
      const idx = rule.indexOf(":");
      const name = idx === -1 ? rule : rule.slice(0, idx);
      const arg = idx === -1 ? "" : rule.slice(idx + 1);
      const check = checks[name];
      if (check && !check(value, arg)) {
        errors[field] = name;
        break;
      }
    }
  }
  return errors;
}
