function groupNotifications(events, route, horizon) {
  const { group_by: groupBy, group_wait: wait, group_interval: interval, repeat_interval: repeat } = route;
  const groups = new Map();
  const lines = [];
  const keyFor = (labels) => (groupBy.length ? groupBy.map((k) => `${k}=${labels[k] === undefined ? "" : labels[k]}`).join(",") : "all");
  const byTime = new Map();
  for (const e of events) {
    if (!byTime.has(e.t)) byTime.set(e.t, []);
    byTime.get(e.t).push(e);
  }
  for (let t = 0; t <= horizon; t++) {
    for (const e of byTime.get(t) || []) {
      const k = keyFor(e.labels);
      if (e.status === "firing") {
        if (!groups.has(k)) groups.set(k, { alerts: new Map(), sent: new Set(), lastSent: null, due: t + wait });
        groups.get(k).alerts.set(e.id, "firing");
      } else if (groups.has(k) && groups.get(k).alerts.has(e.id)) {
        groups.get(k).alerts.set(e.id, "resolved");
      }
    }
    const due = [...groups.keys()].filter((k) => groups.get(k).due === t).sort();
    for (const k of due) {
      const g = groups.get(k);
      const firing = [...g.alerts].filter(([, s]) => s === "firing").map(([id]) => id).sort();
      const resolved = [...g.alerts].filter(([id, s]) => s === "resolved" && g.sent.has(id)).map(([id]) => id).sort();
      const sameSet = firing.length === g.sent.size && firing.every((id) => g.sent.has(id));
      const shouldSend = !sameSet || resolved.length > 0 || (g.lastSent !== null && t - g.lastSent >= repeat && firing.length > 0);
      if (shouldSend) {
        lines.push(`${t} [${k}] firing=${firing.join(",") || "-"} resolved=${resolved.join(",") || "-"}`);
        g.sent = new Set(firing);
        g.lastSent = t;
      }
      for (const [id, s] of [...g.alerts]) if (s === "resolved") g.alerts.delete(id);
      if (g.alerts.size === 0) groups.delete(k);
      else g.due = t + interval;
    }
  }
  return lines;
}
