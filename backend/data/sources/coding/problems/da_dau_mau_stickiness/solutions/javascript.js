function dauMauStickiness(events, month) {
  const year = Number(month.slice(0, 4)), mon = Number(month.slice(5, 7));
  const days = new Date(Date.UTC(year, mon, 0)).getUTCDate();
  const daily = new Map();
  const monthly = new Set();
  for (const [user, date] of events) {
    if (date.slice(0, 7) !== month) continue;
    if (!daily.has(date)) daily.set(date, new Set());
    daily.get(date).add(user);
    monthly.add(user);
  }
  let active = 0;
  for (const s of daily.values()) active += s.size;
  const avgDau = active / days;
  const mau = monthly.size;
  return [avgDau, mau, mau ? avgDau / mau : 0];
}
