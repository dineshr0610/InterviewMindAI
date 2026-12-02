function simpsonsCheck(rows) {
  const winner = (a, b) => {
    const l = BigInt(a[0]) * BigInt(b[1]), r = BigInt(b[0]) * BigInt(a[1]);
    return l > r ? "A" : r > l ? "B" : "tie";
  };
  const seg = new Map();
  const tot = { A: [0, 0], B: [0, 0] };
  for (const [s, v, c, u] of rows) {
    if (!seg.has(s)) seg.set(s, { A: [0, 0], B: [0, 0] });
    seg.get(s)[v][0] += Number(c); seg.get(s)[v][1] += Number(u);
    tot[v][0] += Number(c); tot[v][1] += Number(u);
  }
  const overall = winner(tot.A, tot.B);
  const ws = [...seg.values()].filter((s) => s.A[1] > 0 && s.B[1] > 0).map((s) => winner(s.A, s.B));
  let verdict;
  if (ws.length === 0) verdict = "insufficient";
  else if (ws.every((w) => w === overall)) verdict = "consistent";
  else if (overall !== "tie" && ws.every((w) => w === (overall === "A" ? "B" : "A"))) verdict = "paradox";
  else verdict = "mixed";
  return [overall, verdict];
}
