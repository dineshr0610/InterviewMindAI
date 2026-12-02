function detectThreats(lines, window, bruteThreshold, sprayThreshold, scanThreshold) {
  const failLog = new Map();   // ip -> [{t, user}]
  const dropLog = new Map();   // src -> [{t, port}]
  const raised = new Map();    // ip -> Set(type)
  const scans = new Set();
  const comp = new Set();
  const alerts = [];
  for (const line of lines) {
    const f = line.trim().split(/\s+/);
    if (f.length !== 5 || !/^\d+$/.test(f[0])) continue;
    const t = Number(f[0]);
    if (f[1] === "sshd" && (f[4] === "fail" || f[4] === "ok")) {
      const [, , ip, user, res] = f;
      if (res === "ok") {
        const r = raised.get(ip);
        if (r && r.size > 0 && !comp.has(ip + " " + user)) {
          comp.add(ip + " " + user);
          alerts.push(`${t} COMPROMISE ${ip} ${user}`);
        }
        continue;
      }
      const recent = (failLog.get(ip) || []).filter((e) => e.t >= t - window);
      recent.push({ t, user });
      failLog.set(ip, recent);
      if (!raised.has(ip)) raised.set(ip, new Set());
      const r = raised.get(ip);
      if (recent.length >= bruteThreshold && !r.has("B")) { r.add("B"); alerts.push(`${t} BRUTE_FORCE ${ip}`); }
      const distinct = new Set(recent.map((e) => e.user)).size;
      if (distinct >= sprayThreshold && !r.has("S")) { r.add("S"); alerts.push(`${t} PASSWORD_SPRAY ${ip}`); }
    } else if (f[1] === "fw" && (f[4] === "drop" || f[4] === "allow") && /^\d+$/.test(f[3])) {
      if (f[4] === "allow") continue;
      const src = f[2];
      const recent = (dropLog.get(src) || []).filter((e) => e.t >= t - window);
      recent.push({ t, port: Number(f[3]) });
      dropLog.set(src, recent);
      if (!scans.has(src) && new Set(recent.map((e) => e.port)).size >= scanThreshold) {
        scans.add(src);
        alerts.push(`${t} PORT_SCAN ${src}`);
      }
    }
  }
  return alerts;
}
