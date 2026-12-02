function buildUrl(base, template, pathParams, query) {
  let rest = base;
  let fragment = "";
  const hashAt = rest.indexOf("#");
  if (hashAt >= 0) { fragment = rest.slice(hashAt); rest = rest.slice(0, hashAt); }
  let baseQuery = "";
  const qAt = rest.indexOf("?");
  if (qAt >= 0) { baseQuery = rest.slice(qAt + 1); rest = rest.slice(0, qAt); }
  const filled = template.replace(/:([A-Za-z_][A-Za-z0-9_]*)|\{([A-Za-z_][A-Za-z0-9_]*)\}/g, (m, a, b) => {
    const name = a || b;
    const v = pathParams ? pathParams[name] : undefined;
    if (v === null || v === undefined) throw new Error("missing path param " + name);
    return encodeURIComponent(String(v));
  });
  const tail = filled.replace(/^\/+/, "");
  let url = tail === "" ? rest : rest.replace(/\/+$/, "") + "/" + tail;
  const added = [];
  const overridden = new Set();
  for (const [k, v] of Object.entries(query || {})) {
    if (v === null || v === undefined) continue;
    const values = Array.isArray(v) ? v : [v];
    for (const item of values) {
      if (item === null || item === undefined) continue;
      if (typeof item === "object") throw new TypeError("unsupported query value for " + k);
      added.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(item)));
    }
    overridden.add(k);
  }
  const decode = (s) => { try { return decodeURIComponent(s); } catch (e) { return s; } };
  const kept = baseQuery === "" ? [] : baseQuery.split("&").filter((pair) => pair !== "" && !overridden.has(decode(pair.split("=")[0])));
  const pairs = [...kept, ...added];
  if (pairs.length) url += "?" + pairs.join("&");
  return url + fragment;
}
