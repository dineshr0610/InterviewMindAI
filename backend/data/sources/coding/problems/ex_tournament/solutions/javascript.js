function tally(rows) {
  const t = new Map();
  const get = (n) => { if (!t.has(n)) t.set(n, { n, mp: 0, w: 0, d: 0, l: 0, p: 0 }); return t.get(n); };
  for (const row of rows) {
    const [a, b, r] = row.split(";");
    const A = get(a), B = get(b);
    A.mp++; B.mp++;
    if (r === "win") { A.w++; A.p += 3; B.l++; }
    else if (r === "loss") { B.w++; B.p += 3; A.l++; }
    else { A.d++; B.d++; A.p++; B.p++; }
  }
  const pad = (x) => String(x).padStart(2, " ");
  const out = ["Team                           | MP |  W |  D |  L |  P"];
  const teams = [...t.values()].sort((x, y) => y.p - x.p || (x.n < y.n ? -1 : x.n > y.n ? 1 : 0));
  for (const x of teams) out.push(x.n.padEnd(31, " ") + "| " + [x.mp, x.w, x.d, x.l, x.p].map(pad).join(" | "));
  return out;
}
