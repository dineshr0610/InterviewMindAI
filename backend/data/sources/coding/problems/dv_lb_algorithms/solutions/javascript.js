function balance(backends, events, algorithm) {
  const servers = backends.map((b) => ({ name: b.name, w: b.weight, up: true, cw: 0, conns: [] }));
  const byName = Object.fromEntries(servers.map((s) => [s.name, s]));
  const result = [];
  for (const e of events) {
    const [kind, ts, arg] = e.split(" ");
    const t = Number(ts);
    for (const s of servers) s.conns = s.conns.filter((end) => end > t);
    if (kind === "down") { byName[arg].up = false; byName[arg].cw = 0; continue; }
    if (kind === "up") { byName[arg].up = true; continue; }
    const live = servers.filter((s) => s.up);
    if (live.length === 0) { result.push("503"); continue; }
    let pick;
    if (algorithm === "swrr") {
      const sum = live.reduce((a, s) => a + s.w, 0);
      live.forEach((s) => { s.cw += s.w; });
      pick = live.reduce((a, s) => (s.cw > a.cw ? s : a));
      pick.cw -= sum;
    } else {
      // load = conns / weight, compared exactly with cross-multiplication; earliest wins ties
      pick = live.reduce((a, s) => (s.conns.length * a.w < a.conns.length * s.w ? s : a));
    }
    pick.conns.push(t + Number(arg));
    result.push(pick.name);
  }
  return result;
}
