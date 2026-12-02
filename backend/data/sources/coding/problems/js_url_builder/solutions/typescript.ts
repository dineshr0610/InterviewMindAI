// independent approach: the URL class splits origin/path/search/hash; placeholders are processed by
// a manual scanner instead of one regex
function buildUrl(base: string, template: string, pathParams: Record<string, unknown>, query: Record<string, unknown>): string {
  const parsed = new URL(base);
  const rawAfterOrigin = base.slice(base.indexOf(parsed.host) + parsed.host.length);
  const hashIndex = rawAfterOrigin.indexOf("#");
  const beforeHash = hashIndex === -1 ? rawAfterOrigin : rawAfterOrigin.slice(0, hashIndex);
  const fragment = hashIndex === -1 ? "" : rawAfterOrigin.slice(hashIndex);
  const qIndex = beforeHash.indexOf("?");
  const basePath = qIndex === -1 ? beforeHash : beforeHash.slice(0, qIndex);
  const baseSearch = qIndex === -1 ? "" : beforeHash.slice(qIndex + 1);
  const origin = base.slice(0, base.indexOf(parsed.host) + parsed.host.length);

  const isStart = (c: string) => /[A-Za-z_]/.test(c);
  const isPart = (c: string) => /[A-Za-z0-9_]/.test(c);
  const value = (name: string): string => {
    const v = pathParams?.[name];
    if (v === undefined || v === null) throw new Error(`missing path param ${name}`);
    return encodeURIComponent(`${v}`);
  };
  let filled = "";
  for (let i = 0; i < template.length; ) {
    const c = template[i];
    if (c === ":" && i + 1 < template.length && isStart(template[i + 1])) {
      let j = i + 1;
      while (j < template.length && isPart(template[j])) j++;
      filled += value(template.slice(i + 1, j));
      i = j;
    } else if (c === "{") {
      const close = template.indexOf("}", i);
      const name = close === -1 ? "" : template.slice(i + 1, close);
      if (name && isStart(name[0]) && [...name].every(isPart)) {
        filled += value(name);
        i = close + 1;
      } else {
        filled += c;
        i++;
      }
    } else {
      filled += c;
      i++;
    }
  }
  let start = 0;
  while (filled[start] === "/") start++;
  const tail = filled.slice(start);
  let end = basePath.length;
  while (end > 0 && basePath[end - 1] === "/") end--;
  const path = tail.length === 0 ? basePath : `${basePath.slice(0, end)}/${tail}`;

  const keys = new Set<string>();
  const extra: string[] = [];
  for (const key of Object.keys(query ?? {})) {
    const v = query[key];
    if (v === undefined || v === null) continue;
    keys.add(key);
    for (const item of Array.isArray(v) ? v : [v]) {
      if (item === undefined || item === null) continue;
      if (typeof item !== "string" && typeof item !== "number" && typeof item !== "boolean") {
        throw new TypeError(`unsupported query value for ${key}`);
      }
      extra.push(`${encodeURIComponent(key)}=${encodeURIComponent(String(item))}`);
    }
  }
  const safeDecode = (s: string) => {
    try { return decodeURIComponent(s); } catch { return s; }
  };
  const survivors = baseSearch.split("&").filter((p) => p.length > 0 && !keys.has(safeDecode(p.split("=", 1)[0])));
  const all = survivors.concat(extra);
  return `${origin}${path}${all.length ? "?" + all.join("&") : ""}${fragment}`;
}
