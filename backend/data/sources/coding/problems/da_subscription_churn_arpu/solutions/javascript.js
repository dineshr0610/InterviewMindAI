function subscriptionKpis(subscriptions, month) {
  let y = Number(month.slice(0, 4)), m = Number(month.slice(5, 7)) - 1;
  if (m === 0) { y -= 1; m = 12; }
  const prev = `${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}`;
  const active = (s, e, mo) => s <= mo && (e === "" || mo <= e);
  const before = new Set(), now = new Set();
  let cents = 0;
  for (const [user, start, end, fee] of subscriptions) {
    if (active(start, end, prev)) before.add(user);
    if (active(start, end, month)) { now.add(user); cents += Number(fee); }
  }
  let churned = 0;
  for (const u of before) if (!now.has(u)) churned++;
  const mrr = cents / 100;
  return [before.size, churned, before.size ? churned / before.size : 0, mrr, now.size ? mrr / now.size : 0];
}
