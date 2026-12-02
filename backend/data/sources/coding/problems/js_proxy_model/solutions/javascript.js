function createModel(schema, initial) {
  const data = {};
  const changes = [];
  const fmt = (v) => (v === undefined ? "undefined" : JSON.stringify(v));
  const has = (k) => Object.prototype.hasOwnProperty.call(schema, k);
  function validate(f, v) {
    if (!has(f)) throw new TypeError("unknown field " + f);
    const rule = schema[f];
    if (typeof v !== rule.type || (rule.type === "number" && Number.isNaN(v))) throw new TypeError(f + " must be " + rule.type);
    if (rule.type === "number" && ((rule.min !== undefined && v < rule.min) || (rule.max !== undefined && v > rule.max))) {
      throw new RangeError(f + " out of range");
    }
  }
  for (const k of Object.keys(initial)) {
    validate(k, initial[k]);
    data[k] = initial[k];
  }
  for (const f of Object.keys(schema)) {
    if (schema[f].required && !(f in data)) throw new TypeError(f + " is required");
  }
  return new Proxy(data, {
    get(t, k, r) {
      if (k === "$changes") return changes.slice();
      return Reflect.get(t, k, r);
    },
    set(t, k, v) {
      if (!has(k)) throw new TypeError("unknown field " + String(k));
      if (schema[k].readonly) throw new TypeError(k + " is read-only");
      validate(k, v);
      const old = t[k];
      if (Object.is(old, v) && k in t) return true;
      changes.push(k + ": " + fmt(old) + " -> " + fmt(v));
      t[k] = v;
      return true;
    },
    deleteProperty(t, k) {
      if (!has(k)) throw new TypeError("unknown field " + String(k));
      if (schema[k].required) throw new TypeError(k + " is required");
      if (schema[k].readonly) throw new TypeError(k + " is read-only");
      if (!(k in t)) return true;
      changes.push(k + ": " + fmt(t[k]) + " -> undefined");
      return Reflect.deleteProperty(t, k);
    },
    has(t, k) {
      if (k === "$changes") return false;
      return Reflect.has(t, k);
    },
    defineProperty() {
      throw new TypeError("use assignment");
    },
  });
}
