function lintDeployment(manifest) {
  const out = new Set();
  const get = (o, ...keys) => keys.reduce((a, k) => (a && typeof a === "object" && a[k] !== undefined && a[k] !== null ? a[k] : undefined), o);

  const parseCpu = (s) => {
    if (/^\d+m$/.test(s)) return Number(s.slice(0, -1));
    const m = /^(\d+)(?:\.(\d{1,3}))?$/.exec(s);
    if (!m) return null;
    const frac = (m[2] || "");
    return Number(m[1]) * 1000 + Number((frac + "000").slice(0, 3));
  };
  const parseMem = (s) => {
    const m = /^(\d+)([A-Za-z]*)$/.exec(s);
    if (!m) return null;
    const mult = { "": 1n, k: 1000n, M: 1000000n, G: 1000000000n, T: 1000000000000n, Ki: 1024n, Mi: 1048576n, Gi: 1073741824n, Ti: 1099511627776n }[m[2]];
    if (mult === undefined) return null;
    return BigInt(m[1]) * mult;
  };
  const pinned = (img) => {
    if (img.includes("@")) return true;
    const lastSlash = img.lastIndexOf("/");
    const tail = img.slice(lastSlash + 1);
    const c = tail.lastIndexOf(":");
    return c >= 0 && tail.slice(c + 1) !== "latest";
  };

  const sel = get(manifest, "spec", "selector", "matchLabels") || {};
  const lab = get(manifest, "spec", "template", "metadata", "labels") || {};
  const selKeys = Object.keys(sel);
  if (selKeys.length === 0 || selKeys.some((k) => lab[k] !== sel[k])) out.add("spec.selector: matchLabels must be non-empty and match the template labels");
  const containers = get(manifest, "spec", "template", "spec", "containers") || [];
  if (containers.length === 0) out.add("spec.template.spec.containers: at least one container is required");
  for (const c of containers) {
    const p = "containers[" + (c.name === undefined ? "?" : c.name) + "]";
    if (!pinned(c.image || "")) out.add(p + ".image: pin a tag other than latest or a digest");
    const vals = {};
    for (const kind of ["requests", "limits"]) {
      const block = get(c, "resources", kind) || {};
      for (const r of ["cpu", "memory"]) {
        if (!(r in block)) { out.add(`${p}.resources.${kind}.${r}: missing`); continue; }
        const v = r === "cpu" ? parseCpu(String(block[r])) : parseMem(String(block[r]));
        if (v === null) out.add(`${p}.resources.${kind}.${r}: invalid quantity ${block[r]}`);
        else vals[kind + "." + r] = v;
      }
    }
    for (const r of ["cpu", "memory"]) {
      const a = vals["requests." + r], b = vals["limits." + r];
      if (a !== undefined && b !== undefined && a > b) out.add(`${p}.resources: ${r} request exceeds limit`);
    }
    const ports = c.ports || [];
    const named = new Set(ports.filter((x) => x.name !== undefined).map((x) => x.name));
    const counts = {};
    for (const x of ports) {
      counts[x.containerPort] = (counts[x.containerPort] || 0) + 1;
      if (counts[x.containerPort] === 2) out.add(`${p}.ports: duplicate containerPort ${x.containerPort}`);
    }
    for (const probe of ["livenessProbe", "readinessProbe"]) {
      if (c[probe] === undefined || c[probe] === null) { out.add(`${p}.${probe}: missing`); continue; }
      for (const h of ["httpGet", "tcpSocket"]) {
        const port = get(c[probe], h, "port");
        if (typeof port === "string" && !named.has(port)) out.add(`${p}.${probe}: unknown port name ${port}`);
      }
    }
  }
  return [...out].sort();
}
