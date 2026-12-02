function cacheDecision(entry, request, now) {
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const parseDate = (s) => {
    if (typeof s !== "string") return null;
    const m = /^(Mon|Tue|Wed|Thu|Fri|Sat|Sun), (\d{2}) (\w{3}) (\d{4}) (\d{2}):(\d{2}):(\d{2}) GMT$/.exec(s.trim());
    if (!m || MONTHS.indexOf(m[3]) < 0) return null;
    return Date.UTC(+m[4], MONTHS.indexOf(m[3]), +m[2], +m[5], +m[6], +m[7]) / 1000;
  };
  const parseCC = (s) => {
    const map = new Map();
    if (!s) return map;
    const re = /\s*([^=,\s]+)\s*(?:=\s*("([^"]*)"|[^,]*))?\s*(?:,|$)/g;
    let m;
    while ((m = re.exec(s)) !== null && m[0] !== "") {
      const name = m[1].toLowerCase();
      const raw = m[3] !== undefined ? m[3] : m[2] !== undefined ? m[2].trim() : null;
      if (map.has(name)) continue;
      map.set(name, raw);
      if (re.lastIndex >= s.length) break;
    }
    return map;
  };
  const num = (map, name) => {
    if (!map.has(name)) return null;
    const v = map.get(name);
    return v !== null && /^\d+$/.test(v) ? Number(v) : null;
  };
  const rh = entry.headers || {}, qh = request.headers || {};
  const rcc = parseCC(rh["cache-control"]), qcc = parseCC(qh["cache-control"]);
  const result = (decision, age, lifetime, conditional = {}) => ({ decision, age, lifetime, conditional });
  if (request.method !== "GET" && request.method !== "HEAD") return result("fetch", null, null);
  if (rcc.has("no-store") || qcc.has("no-store")) return result("fetch", null, null);
  const dateValue = parseDate(rh.date) !== null ? parseDate(rh.date) : entry.storedAt;
  const ageValue = rh.age !== undefined && /^\d+$/.test(String(rh.age).trim()) ? Number(String(rh.age).trim()) : 0;
  const age = Math.max(Math.max(0, entry.storedAt - dateValue), ageValue) + (now - entry.storedAt);
  const heuristicStatuses = [200, 203, 204, 206, 300, 301, 308, 404, 405, 410, 414, 501];
  const maxAge = num(rcc, "max-age");
  let lifetime = 0;
  let explicit = false;
  if (maxAge !== null) { lifetime = maxAge; explicit = true; }
  else if (rh.expires !== undefined) {
    explicit = true;
    const e = parseDate(rh.expires);
    lifetime = e === null ? 0 : Math.max(0, e - dateValue);
  } else {
    const lm = parseDate(rh["last-modified"]);
    if (lm !== null && lm < dateValue && heuristicStatuses.includes(entry.status)) lifetime = Math.floor((dateValue - lm) / 10);
  }
  if (!explicit && !heuristicStatuses.includes(entry.status)) return result("fetch", age, lifetime);
  let usable = !(rcc.has("no-cache") || qcc.has("no-cache"));
  if (usable) {
    const qMaxAge = num(qcc, "max-age");
    const minFresh = num(qcc, "min-fresh");
    const limitsOk = (qMaxAge === null || age <= qMaxAge) && (minFresh === null || lifetime - age >= minFresh);
    if (lifetime > age) usable = limitsOk;
    else if (qcc.has("max-stale") && !rcc.has("must-revalidate")) {
      const ms = qcc.get("max-stale");
      const within = ms === null ? true : /^\d+$/.test(ms) ? age - lifetime <= Number(ms) : false;
      usable = within && limitsOk;
    } else usable = false;
  }
  if (usable) return result("use", age, lifetime);
  const conditional = {};
  if (rh.etag !== undefined) conditional["if-none-match"] = rh.etag;
  if (rh["last-modified"] !== undefined) conditional["if-modified-since"] = rh["last-modified"];
  if (Object.keys(conditional).length) return result("revalidate", age, lifetime, conditional);
  return result("fetch", age, lifetime);
}
