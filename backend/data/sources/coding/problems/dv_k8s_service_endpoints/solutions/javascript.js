function serviceEndpoints(service, pods) {
  const sel = service.selector || {};
  const keys = Object.keys(sel);
  if (keys.length === 0) return [];
  const publish = service.publishNotReadyAddresses === true;
  const ipNum = (ip) => ip.split(".").reduce((acc, o) => acc * 256 + Number(o), 0);
  const members = pods.filter((p) => {
    const labels = p.labels || {};
    if (!keys.every((k) => labels[k] === sel[k])) return false;
    if (!p.ip || p.phase === "Succeeded" || p.phase === "Failed") return false;
    if (publish) return true;
    return p.ready === true && p.terminating !== true;
  });
  return (service.ports || []).map((sp) => {
    const target = sp.targetPort === undefined ? sp.port : sp.targetPort;
    const seen = new Map();
    for (const p of members) {
      let port = null;
      if (typeof target === "number") port = target;
      else {
        const hit = (p.containerPorts || []).find((c) => c.name === target);
        if (hit) port = hit.containerPort;
      }
      if (port !== null) seen.set(p.ip + ":" + port, [ipNum(p.ip), port]);
    }
    const list = [...seen.entries()].sort((a, b) => a[1][0] - b[1][0] || a[1][1] - b[1][1]).map((e) => e[0]);
    const label = sp.name ? sp.name : String(sp.port);
    return label + " " + (list.length ? list.join(",") : "-");
  });
}
