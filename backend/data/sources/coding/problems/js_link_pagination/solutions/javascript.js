function parseLinkHeader(value) {
  const result = {};
  if (!value) return result;
  let i = 0;
  const n = value.length;
  const skipWs = () => { while (i < n && /\s/.test(value[i])) i++; };
  while (i < n) {
    skipWs();
    if (value[i] !== "<") {
      while (i < n && value[i] !== ",") i++;
      i++;
      continue;
    }
    const close = value.indexOf(">", i);
    if (close < 0) break;
    const uri = value.slice(i + 1, close);
    i = close + 1;
    const params = {};
    while (true) {
      skipWs();
      if (i >= n || value[i] === ",") { i++; break; }
      if (value[i] !== ";") { while (i < n && value[i] !== ",") i++; i++; break; }
      i++;
      skipWs();
      let name = "";
      while (i < n && /[^\s=;,]/.test(value[i])) name += value[i++];
      skipWs();
      let val = "";
      if (value[i] === "=") {
        i++;
        skipWs();
        if (value[i] === '"') {
          i++;
          while (i < n && value[i] !== '"') { if (value[i] === "\\" && i + 1 < n) i++; val += value[i++]; }
          i++;
        } else {
          while (i < n && /[^\s;,]/.test(value[i])) val += value[i++];
        }
      }
      name = name.toLowerCase();
      if (name && !(name in params)) params[name] = val;
    }
    if (params.rel !== undefined && uri) {
      for (const r of params.rel.split(/\s+/).filter(Boolean)) {
        const key = r.toLowerCase();
        if (!(key in result)) result[key] = uri;
      }
    }
  }
  return result;
}

async function fetchAllPages(fetchFn, url, { maxPages }) {
  const items = [];
  const seen = new Set();
  let pages = 0;
  let next = url;
  while (next !== null) {
    if (pages >= maxPages) return { items, pages, truncated: true };
    if (seen.has(next)) throw new Error("pagination loop at " + next);
    seen.add(next);
    const res = await fetchFn(next);
    if (!res.ok) throw new Error("HTTP " + res.status + " for " + next);
    items.push(...(await res.json()));
    pages++;
    const links = parseLinkHeader(res.headers.get("link"));
    next = links.next ? new URL(links.next, next).href : null;
  }
  return { items, pages, truncated: false };
}
