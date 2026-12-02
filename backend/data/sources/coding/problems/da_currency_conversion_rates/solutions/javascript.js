function scaled(text, places) {
  const [whole, frac = ""] = text.split(".");
  return BigInt(whole) * 10n ** BigInt(places) + BigInt((frac + "0".repeat(places)).slice(0, places));
}

function convertToUsd(transactions, rates) {
  const table = new Map();
  for (const [date, cur, rate] of rates) {
    if (!table.has(cur)) table.set(cur, []);
    table.get(cur).push([date, scaled(rate, 6)]);
  }
  for (const list of table.values()) list.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  const out = [];
  for (const [id, date, amount, cur] of transactions) {
    const cents = scaled(amount, 2);
    let micro = null;
    if (cur === "USD") micro = 1000000n;
    else {
      const list = table.get(cur) || [];
      let lo = 0, hi = list.length;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (list[mid][0] <= date) lo = mid + 1; else hi = mid; }
      if (lo > 0) micro = list[lo - 1][1];
    }
    if (micro === null) { out.push([id, "NO_RATE"]); continue; }
    const usd = (2n * cents * micro + 1000000n) / 2000000n;
    out.push([id, `${usd / 100n}.${String(usd % 100n).padStart(2, "0")}`]);
  }
  return out;
}
