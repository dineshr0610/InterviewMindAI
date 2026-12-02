function buildScd2(snapshots) {
  const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const latest = new Map();
  for (const [date, cid, tier, city] of snapshots) latest.set(cid + "\u0000" + date, [cid, date, tier, city]);
  const per = new Map();
  for (const [cid, date, tier, city] of latest.values()) {
    if (!per.has(cid)) per.set(cid, []);
    per.get(cid).push([date, tier, city]);
  }
  const dayBefore = (s) => {
    const t = Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) - 86400000;
    return new Date(t).toISOString().slice(0, 10);
  };
  const out = [];
  for (const cid of [...per.keys()].sort(cmp)) {
    const snaps = per.get(cid).sort((a, b) => cmp(a[0], b[0]));
    const versions = [];
    for (const [date, tier, city] of snaps) {
      const last = versions[versions.length - 1];
      if (!last || last[1] !== tier || last[2] !== city) versions.push([date, tier, city]);
    }
    versions.forEach(([start, tier, city], i) => {
      const isLast = i === versions.length - 1;
      out.push([cid, String(i + 1), tier, city, start, isLast ? "9999-12-31" : dayBefore(versions[i + 1][0]), isLast ? "Y" : "N"]);
    });
  }
  return out;
}
