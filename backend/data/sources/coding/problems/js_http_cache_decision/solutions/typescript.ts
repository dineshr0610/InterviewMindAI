type Entry = { status: number; storedAt: number; headers: Record<string, string> };
type Req = { method: string; headers: Record<string, string> };
type Decision = { decision: "use" | "revalidate" | "fetch"; age: number | null; lifetime: number | null; conditional: Record<string, string> };

// independent approach: a char-level directive tokenizer and Date.parse guarded by a strict format check
function cacheDecision(entry: Entry, request: Req, now: number): Decision {
  const directives = (header: string | undefined): Record<string, string | true> => {
    const out: Record<string, string | true> = {};
    if (!header) return out;
    let i = 0;
    while (i < header.length) {
      while (i < header.length && (header[i] === " " || header[i] === ",")) i++;
      let name = "";
      while (i < header.length && !"=, ".includes(header[i])) name += header[i++];
      while (header[i] === " ") i++;
      let value: string | true = true;
      if (header[i] === "=") {
        i++;
        while (header[i] === " ") i++;
        if (header[i] === '"') {
          const end = header.indexOf('"', i + 1);
          value = header.slice(i + 1, end === -1 ? header.length : end);
          i = end === -1 ? header.length : end + 1;
        } else {
          let v = "";
          while (i < header.length && header[i] !== ",") v += header[i++];
          value = v.trim();
        }
      }
      while (i < header.length && header[i] !== ",") i++;
      const key = name.toLowerCase();
      if (key && !(key in out)) out[key] = value;
    }
    return out;
  };
  const seconds = (d: Record<string, string | true>, key: string): number | undefined => {
    const v = d[key];
    return typeof v === "string" && /^[0-9]+$/.test(v) ? parseInt(v, 10) : undefined;
  };
  const httpDate = (v: string | undefined): number | undefined => {
    if (v === undefined) return undefined;
    const s = v.trim();
    if (!/^[A-Z][a-z]{2}, \d\d [A-Z][a-z]{2} \d{4} \d\d:\d\d:\d\d GMT$/.test(s)) return undefined;
    const ms = Date.parse(s);
    return Number.isNaN(ms) ? undefined : Math.floor(ms / 1000);
  };
  const h = entry.headers ?? {};
  const resCC = directives(h["cache-control"]);
  const reqCC = directives((request.headers ?? {})["cache-control"]);
  if (!["GET", "HEAD"].includes(request.method) || "no-store" in resCC || "no-store" in reqCC) {
    return { decision: "fetch", age: null, lifetime: null, conditional: {} };
  }
  const date = httpDate(h.date) ?? entry.storedAt;
  const ageHeader = h.age !== undefined && /^\s*[0-9]+\s*$/.test(h.age) ? parseInt(h.age, 10) : 0;
  const apparent = entry.storedAt - date > 0 ? entry.storedAt - date : 0;
  const age = (apparent > ageHeader ? apparent : ageHeader) + now - entry.storedAt;
  const HEURISTIC = new Set([200, 203, 204, 206, 300, 301, 308, 404, 405, 410, 414, 501]);
  const maxAge = seconds(resCC, "max-age");
  let lifetime: number;
  let explicit = true;
  if (maxAge !== undefined) lifetime = maxAge;
  else if (h.expires !== undefined) {
    const exp = httpDate(h.expires);
    lifetime = exp === undefined ? 0 : Math.max(0, exp - date);
  } else {
    explicit = false;
    const lm = httpDate(h["last-modified"]);
    lifetime = lm !== undefined && lm < date && HEURISTIC.has(entry.status) ? Math.floor((date - lm) / 10) : 0;
  }
  const done = (decision: Decision["decision"], conditional: Record<string, string> = {}): Decision => ({ decision, age, lifetime, conditional });
  if (!explicit && !HEURISTIC.has(entry.status)) return done("fetch");
  const requestLimits = (): boolean => {
    const qa = seconds(reqCC, "max-age");
    const mf = seconds(reqCC, "min-fresh");
    if (qa !== undefined && age > qa) return false;
    if (mf !== undefined && lifetime - age < mf) return false;
    return true;
  };
  let canUse = false;
  if (!("no-cache" in resCC) && !("no-cache" in reqCC)) {
    if (lifetime > age) canUse = requestLimits();
    else if ("max-stale" in reqCC && !("must-revalidate" in resCC)) {
      const tolerance = reqCC["max-stale"];
      const okStale = tolerance === true || (/^[0-9]+$/.test(tolerance) && age - lifetime <= parseInt(tolerance, 10));
      canUse = okStale && requestLimits();
    }
  }
  if (canUse) return done("use");
  const cond: Record<string, string> = {};
  if (typeof h.etag === "string") cond["if-none-match"] = h.etag;
  if (typeof h["last-modified"] === "string") cond["if-modified-since"] = h["last-modified"];
  return Object.keys(cond).length > 0 ? done("revalidate", cond) : done("fetch");
}
