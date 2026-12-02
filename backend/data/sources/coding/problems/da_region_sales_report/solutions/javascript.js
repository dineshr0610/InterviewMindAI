function money(c) {
  const whole = Math.floor(c / 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${whole}.${String(c % 100).padStart(2, "0")}`;
}

function salesReport(orders) {
  const agg = new Map();
  for (const [region, cents] of orders) {
    if (!agg.has(region)) agg.set(region, [0, 0]);
    const a = agg.get(region);
    a[0] += 1; a[1] += Number(cents);
  }
  let totalOrders = 0, total = 0;
  for (const [n, c] of agg.values()) { totalOrders += n; total += c; }
  const avg = (c, n) => (n === 0 ? 0 : Math.floor((2 * c + n) / (2 * n)));
  const pct = (part) => {
    if (total === 0) return "0.0%";
    const t = Math.floor((2000 * part + total) / (2 * total));
    return `${Math.floor(t / 10)}.${t % 10}%`;
  };
  const rows = [...agg.entries()].sort((x, y) => (y[1][1] - x[1][1]) || (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0));
  const out = [["Region", "Orders", "Revenue", "Avg Order", "Share"]];
  for (const [region, [n, c]] of rows) out.push([region, String(n), money(c), money(avg(c, n)), pct(c)]);
  out.push(["TOTAL", String(totalOrders), money(total), money(avg(total, totalOrders)), total ? "100.0%" : "0.0%"]);
  return out;
}
