function matchRoutes(routes, requests) {
  const segs = (p) => p.split("/").filter((s) => s !== "");
  const table = routes.map((r, index) => {
    const sp = r.indexOf(" ");
    return { method: r.slice(0, sp), parts: segs(r.slice(sp + 1)), index };
  });
  return requests.map((req) => {
    const sp = req.indexOf(" ");
    const method = req.slice(0, sp);
    const parts = segs(req.slice(sp + 1).split("?")[0]);
    const allowed = new Set();
    let best = null;
    for (const route of table) {
      if (route.parts.length !== parts.length) continue;
      const params = [];
      let shape = "";
      let ok = true;
      for (let k = 0; k < parts.length && ok; k++) {
        const p = route.parts[k];
        if (p.length >= 2 && p[0] === "{" && p[p.length - 1] === "}") { params.push(p.slice(1, -1) + "=" + parts[k]); shape += "1"; }
        else if (p === parts[k]) shape += "0";
        else ok = false;
      }
      if (!ok) continue;
      allowed.add(route.method);
      if (route.method !== method) continue;
      if (best === null || shape < best.shape) best = { shape, index: route.index, params };
    }
    if (allowed.size === 0) return "404";
    if (best === null) return "405 " + [...allowed].sort().join(",");
    return best.params.length ? best.index + " " + best.params.join(",") : String(best.index);
  });
}
