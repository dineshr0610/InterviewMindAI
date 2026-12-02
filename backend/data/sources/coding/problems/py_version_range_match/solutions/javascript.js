function parseVersion(text, full) {
  const t = text.trim();
  if (!/^[0-9]+(\.[0-9]+){0,2}$/.test(t)) throw new Error("bad");
  const parts = t.split(".").map(Number);
  if (full && parts.length !== 3) throw new Error("bad");
  return parts;
}

function cmp(a, b) {
  for (let i = 0; i < 3; i++) {
    if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1;
  }
  return 0;
}

function pad(p) {
  const out = p.slice();
  while (out.length < 3) out.push(0);
  return out;
}

function clause(raw) {
  const c = raw.trim();
  if (c === "") throw new Error("empty");
  let op = null;
  let body = c;
  for (const candidate of [">=", "<=", "~=", "==", "!=", ">", "<", "^", "~"]) {
    if (c.startsWith(candidate)) { op = candidate; body = c.slice(candidate.length).trim(); break; }
  }
  if (op === null) op = "==";
  if ((op === "==" || op === "!=") && body.endsWith(".*")) {
    const prefix = parseVersion(body.slice(0, -2), false);
    if (prefix.length > 2) throw new Error("bad");
    const inside = (v) => prefix.every((x, i) => v[i] === x);
    return op === "==" ? inside : (v) => !inside(v);
  }
  if (op === "~=") {
    const parts = parseVersion(body, false);
    if (parts.length === 1) throw new Error("bad");
    const lo = pad(parts);
    const fixed = parts.slice(0, -1);
    return (v) => cmp(v, lo) >= 0 && fixed.every((x, i) => v[i] === x);
  }
  if (op === "^") {
    const [x, y, z] = parseVersion(body, true);
    const hi = x > 0 ? [x + 1, 0, 0] : (y > 0 ? [0, y + 1, 0] : [0, 0, z + 1]);
    return (v) => cmp(v, [x, y, z]) >= 0 && cmp(v, hi) < 0;
  }
  if (op === "~") {
    const [x, y, z] = parseVersion(body, true);
    return (v) => cmp(v, [x, y, z]) >= 0 && cmp(v, [x, y + 1, 0]) < 0;
  }
  const t = pad(parseVersion(body, false));
  const table = {
    ">=": (v) => cmp(v, t) >= 0, "<=": (v) => cmp(v, t) <= 0, ">": (v) => cmp(v, t) > 0,
    "<": (v) => cmp(v, t) < 0, "==": (v) => cmp(v, t) === 0, "!=": (v) => cmp(v, t) !== 0,
  };
  return table[op];
}

function matchingVersions(versions, spec) {
  let alternatives;
  try {
    alternatives = spec.split("||").map((alt) => alt.split(",").map(clause));
  } catch (e) {
    return ["invalid"];
  }
  const keyed = versions.map((v) => [v.split(".").map(Number), v]);
  keyed.sort((a, b) => cmp(a[0], b[0]));
  return keyed.filter(([k]) => alternatives.some((alt) => alt.every((c) => c(k)))).map(([, v]) => v);
}
