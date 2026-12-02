function filteredSearch(query, records, filter, k) {
  const isNum = (x) => typeof x === "number";
  const eq = (a, b) => {
    if (typeof a === "boolean" || typeof b === "boolean") return typeof a === "boolean" && typeof b === "boolean" && a === b;
    if (isNum(a) && isNum(b)) return a === b;
    if (typeof a === "string" && typeof b === "string") return a === b;
    return a === null && b === null;
  };
  const cmpOk = (a, b, op) => {
    if (!((isNum(a) && isNum(b)) || (typeof a === "string" && typeof b === "string"))) return false;
    if (op === "$gt") return a > b;
    if (op === "$gte") return a >= b;
    if (op === "$lt") return a < b;
    return a <= b;
  };
  const check = (present, value, op, arg) => {
    if (op === "$exists") return present === arg;
    if (!present) return op === "$ne" || op === "$nin";
    const values = Array.isArray(value) ? value : [value];
    if (op === "$eq") return values.some((v) => eq(v, arg));
    if (op === "$ne") return !values.some((v) => eq(v, arg));
    if (op === "$in") return values.some((v) => arg.some((a) => eq(v, a)));
    if (op === "$nin") return !values.some((v) => arg.some((a) => eq(v, a)));
    if (Array.isArray(value)) return false;
    return cmpOk(value, arg, op);
  };
  const match = (meta, f) => {
    for (const [key, cond] of Object.entries(f)) {
      let ok;
      if (key === "$and") ok = cond.every((g) => match(meta, g));
      else if (key === "$or") ok = cond.some((g) => match(meta, g));
      else if (key === "$not") ok = !match(meta, cond);
      else {
        const ops = cond !== null && typeof cond === "object" && !Array.isArray(cond) ? cond : { $eq: cond };
        const present = Object.prototype.hasOwnProperty.call(meta, key);
        ok = Object.entries(ops).every(([op, arg]) => check(present, meta[key], op, arg));
      }
      if (!ok) return false;
    }
    return true;
  };
  const hits = [];
  for (const rec of records) {
    if (!match(rec.metadata || {}, filter)) continue;
    let s = 0;
    for (let i = 0; i < query.length; i++) s += query[i] * rec.vector[i];
    hits.push([s, rec.id]);
  }
  hits.sort((a, b) => b[0] - a[0] || (a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0));
  return hits.slice(0, k).map((h) => h[1]);
}
