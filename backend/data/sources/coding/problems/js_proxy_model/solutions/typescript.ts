type FieldRule = {
  type: "string" | "number" | "boolean";
  required?: boolean;
  readonly?: boolean;
  min?: number;
  max?: number;
};
type Schema = Record<string, FieldRule>;

// independent approach: values live in a Map; the proxy target is an empty object whose
// own keys are kept in sync only for key enumeration, and every rule is a small check list
function createModel(schema: Schema, initial: Record<string, unknown>): Record<string, unknown> {
  const values = new Map<string, unknown>();
  const log: string[] = [];
  const show = (v: unknown): string => (typeof v === "undefined" ? "undefined" : JSON.stringify(v));
  const ruleOf = (field: string): FieldRule => {
    const rule = Object.prototype.hasOwnProperty.call(schema, field) ? schema[field] : undefined;
    if (rule === undefined) throw new TypeError(`unknown field ${field}`);
    return rule;
  };
  const check = (field: string, value: unknown): void => {
    const rule = ruleOf(field);
    const okType = typeof value === rule.type && !(typeof value === "number" && value !== value);
    if (!okType) throw new TypeError(`${field} must be ${rule.type}`);
    if (rule.type === "number") {
      const n = value as number;
      if (typeof rule.min === "number" && n < rule.min) throw new RangeError(`${field} out of range`);
      if (typeof rule.max === "number" && n > rule.max) throw new RangeError(`${field} out of range`);
    }
  };
  for (const [k, v] of Object.entries(initial)) {
    check(k, v);
    values.set(k, v);
  }
  const missing = Object.entries(schema).find(([f, r]) => r.required === true && !values.has(f));
  if (missing) throw new TypeError(`${missing[0]} is required`);
  const target: Record<string, unknown> = {};
  for (const [k, v] of values) target[k] = v;
  const handler: ProxyHandler<Record<string, unknown>> = {
    get(t, key) {
      if (key === "$changes") return [...log];
      if (typeof key === "string" && values.has(key)) return values.get(key);
      return Reflect.get(t, key);
    },
    set(t, key, value) {
      const field = String(key);
      const rule = ruleOf(field);
      if (rule.readonly === true) throw new TypeError(`${field} is read-only`);
      check(field, value);
      if (values.has(field) && Object.is(values.get(field), value)) return true;
      log.push(`${field}: ${show(values.get(field))} -> ${show(value)}`);
      values.set(field, value);
      t[field] = value;
      return true;
    },
    deleteProperty(t, key) {
      const field = String(key);
      const rule = ruleOf(field);
      if (rule.required === true) throw new TypeError(`${field} is required`);
      if (rule.readonly === true) throw new TypeError(`${field} is read-only`);
      if (values.has(field)) {
        log.push(`${field}: ${show(values.get(field))} -> undefined`);
        values.delete(field);
        delete t[field];
      }
      return true;
    },
    has(t, key) {
      return key !== "$changes" && (typeof key === "string" ? values.has(key) : Reflect.has(t, key));
    },
    defineProperty(): boolean {
      throw new TypeError("use assignment");
    },
  };
  return new Proxy(target, handler);
}
