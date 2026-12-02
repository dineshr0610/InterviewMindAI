function maskPii(text) {
  const patterns = [
    ["EMAIL", /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g],
    ["CARD", /(?<![0-9])[0-9](?:[ -]?[0-9]){12,18}(?![0-9])/g],
    ["IPV4", /(?<![0-9])(?<![0-9]\.)(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?!\.?[0-9])/g],
    ["PHONE", /(?<![0-9+])(?:\+[0-9]{1,3}[ -]?)?(?:\([0-9]{3}\)|[0-9]{3})[ -]?[0-9]{3}[ -]?[0-9]{4}(?![0-9])/g],
  ];
  const luhn = (s) => {
    const digits = s.replace(/[^0-9]/g, "").split("").map(Number).reverse();
    let total = 0;
    digits.forEach((d, i) => { if (i % 2 === 1) { d *= 2; if (d > 9) d -= 9; } total += d; });
    return total % 10 === 0;
  };
  const valid = (cat, s) => cat === "CARD" ? luhn(s) : cat === "IPV4" ? s.split(".").every((p) => Number(p) <= 255) : true;
  const spans = [];
  for (const [cat, re] of patterns) {
    for (const m of text.matchAll(re)) {
      const a = m.index, b = m.index + m[0].length;
      if (valid(cat, m[0]) && spans.every(([s, e]) => b <= s || a >= e)) spans.push([a, b, cat, m[0]]);
    }
  }
  spans.sort((x, y) => x[0] - y[0]);
  const numbers = new Map();
  const next = { EMAIL: 0, CARD: 0, IPV4: 0, PHONE: 0 };
  const counts = { EMAIL: 0, CARD: 0, IPV4: 0, PHONE: 0 };
  let out = "", pos = 0;
  for (const [a, b, cat, value] of spans) {
    const key = cat + "\u0000" + value;
    if (!numbers.has(key)) numbers.set(key, ++next[cat]);
    counts[cat]++;
    out += text.slice(pos, a) + "[" + cat + "_" + numbers.get(key) + "]";
    pos = b;
  }
  out += text.slice(pos);
  return [out, "EMAIL=" + counts.EMAIL, "CARD=" + counts.CARD, "IPV4=" + counts.IPV4, "PHONE=" + counts.PHONE];
}
