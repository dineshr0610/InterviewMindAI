function simulateFailover(n, timeout, events) {
  const nodes = [];
  for (let i = 1; i <= n; i++) nodes.push({ id: i, alive: true, idx: 0 });
  const majority = Math.floor(n / 2) + 1;
  let leader = nodes[0];
  let lostAt = -1;
  let clock = 0;
  const lines = [];
  const alive = () => nodes.filter((x) => x.alive);
  const elect = (limit) => {
    if (leader !== null) return;
    const at = Math.max(lostAt + timeout, clock);
    if (at > limit) return;
    const cands = alive();
    if (cands.length < majority) return;
    cands.sort((a, b) => b.idx - a.idx || a.id - b.id);
    leader = cands[0];
    lines.push(`${at}: leader ${leader.id} elected (log ${leader.idx})`);
  };
  for (const e of events) {
    const [ts, op, who] = e.split(" ");
    const t = Number(ts);
    elect(t);
    clock = t;
    if (op === "down") {
      const x = nodes[Number(who) - 1];
      x.alive = false;
      if (leader === x) { leader = null; lostAt = t; lines.push(`${t}: leader ${x.id} lost`); }
    } else if (op === "up") {
      const x = nodes[Number(who) - 1];
      x.alive = true;
      if (leader !== null) x.idx = leader.idx;
    } else if (leader === null) {
      lines.push(`${t}: write rejected (no leader)`);
    } else if (alive().length < majority) {
      lines.push(`${t}: write rejected (no quorum)`);
    } else {
      const next = leader.idx + 1;
      for (const x of alive()) x.idx = next;
      lines.push(`${t}: write ${next} committed by ${leader.id}`);
    }
    elect(t);
  }
  elect(Infinity);
  return lines;
}
