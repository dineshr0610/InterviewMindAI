type FieldCheck = (value: string, arg: string) => boolean;

function validateForm(values: any, rules: any): any {
  const read = (field: string): string =>
    typeof values[field] === "string" && Object.prototype.hasOwnProperty.call(values, field) ? values[field].trim() : "";
  const emailOk = (v: string): boolean => {
    if (/\s/.test(v)) return false;
    const at = v.indexOf("@");
    if (at <= 0 || v.indexOf("@", at + 1) !== -1) return false;
    const domain = v.slice(at + 1);
    return domain.indexOf(".") !== -1 && domain[0] !== "." && domain[domain.length - 1] !== "." && domain.indexOf("..") === -1;
  };
  const checks: Record<string, FieldCheck> = {
    min: (v, a) => v.length >= parseInt(a, 10),
    max: (v, a) => v.length <= parseInt(a, 10),
    email: (v) => emailOk(v),
    numeric: (v) => /^-?\d+$/.test(v),
    match: (v, a) => v === read(a),
  };
  const errors: Record<string, string> = {};
  for (const field of Object.keys(rules)) {
    const list: string[] = rules[field];
    const value = read(field);
    if (value.length === 0) {
      if (list.indexOf("required") !== -1) errors[field] = "required";
      continue;
    }
    for (const rule of list) {
      const [name, ...rest] = rule.split(":");
      const check = checks[name];
      if (check !== undefined && !check(value, rest.join(":"))) {
        errors[field] = name;
        break;
      }
    }
  }
  return errors;
}
