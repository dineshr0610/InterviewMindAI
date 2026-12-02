function rollingUpdate(replicas, maxSurge, maxUnavailable, newPodsBecomeReady) {
  const isZero = (v) => v === "0" || v === "0%";
  if (isZero(maxSurge) && isZero(maxUnavailable)) return ["ERROR maxUnavailable and maxSurge cannot both be 0"];
  const scaled = (v, up) => {
    if (!v.endsWith("%")) return parseInt(v, 10);
    const x = parseInt(v, 10) * replicas;
    return up ? Math.ceil(x / 100) : Math.floor(x / 100);
  };
  const surge = scaled(maxSurge, true);
  let unavail = scaled(maxUnavailable, false);
  if (surge === 0 && unavail === 0) unavail = 1;
  const maxTotal = replicas + surge;
  const minAvailable = replicas - unavail;
  const log = [`surge=${surge} unavailable=${unavail}`];
  let s = { old: replicas, created: 0, ready: 0 };
  for (let t = 1; !(s.old === 0 && s.ready === replicas); t++) {
    const prev = JSON.stringify(s);
    const ready = newPodsBecomeReady ? s.created : s.ready;
    const removable = Math.min(s.old, Math.max(0, s.old + ready - minAvailable));
    const old = s.old - removable;
    const create = Math.max(0, Math.min(maxTotal - old - s.created, replicas - s.created));
    s = { old, created: s.created + create, ready };
    log.push(`t${t} old=${s.old} new=${s.created} ready=${s.ready}`);
    if (JSON.stringify(s) === prev) { log.push("STALLED"); break; }
  }
  return log;
}
