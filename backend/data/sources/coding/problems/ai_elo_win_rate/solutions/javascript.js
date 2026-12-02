function arenaLeaderboard(models, battles, k, initial) {
  const rating = new Map(), games = new Map(), points = new Map();
  for (const m of models) { rating.set(m, initial); games.set(m, 0); points.set(m, 0); }
  for (const [a, b, outcome] of battles) {
    if (!rating.has(a) || !rating.has(b) || a === b || !["a", "b", "tie"].includes(outcome)) continue;
    const ra = rating.get(a), rb = rating.get(b);
    const ea = 1 / (1 + Math.pow(10, (rb - ra) / 400));
    const sa = outcome === "a" ? 1 : outcome === "b" ? 0 : 0.5;
    rating.set(a, ra + k * (sa - ea));
    rating.set(b, rb + k * ((1 - sa) - (1 - ea)));
    games.set(a, games.get(a) + 1); games.set(b, games.get(b) + 1);
    points.set(a, points.get(a) + sa); points.set(b, points.get(b) + 1 - sa);
  }
  const order = [...models].sort((x, y) => {
    const d = rating.get(x) - rating.get(y);
    if (Math.abs(d) > 1e-9) return d > 0 ? -1 : 1;
    return x < y ? -1 : x > y ? 1 : 0;
  });
  return order.map((m) => [m, rating.get(m), games.get(m) ? points.get(m) / games.get(m) : 0, games.get(m)]);
}
