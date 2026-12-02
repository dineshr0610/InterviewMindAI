function expandCronField(field, minValue, maxValue) {
  const values = new Set();
  const isDigits = (s) => /^[0-9]+$/.test(s);
  for (const item of field.split(",")) {
    const si = item.indexOf("/");
    const base = si >= 0 ? item.slice(0, si) : item;
    let step = 1;
    if (si >= 0) {
      const st = item.slice(si + 1);
      if (!isDigits(st) || Number(st) === 0) return [];
      step = Number(st);
    }
    let lo, hi;
    if (base === "*") {
      lo = minValue;
      hi = maxValue;
    } else {
      const di = base.indexOf("-");
      const a = di >= 0 ? base.slice(0, di) : base;
      const b = di >= 0 ? base.slice(di + 1) : null;
      if (!isDigits(a) || (b !== null && !isDigits(b))) return [];
      lo = Number(a);
      hi = b !== null ? Number(b) : si >= 0 ? maxValue : lo;
      if (lo < minValue || hi > maxValue || lo > hi) return [];
    }
    for (let v = lo; v <= hi; v += step) values.add(v);
  }
  return [...values].sort((x, y) => x - y);
}
