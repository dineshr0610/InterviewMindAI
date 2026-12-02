function vlq(mode, values) {
  const out = [];
  if (mode === "encode") {
    for (let v of values) {
      const bytes = [];
      do { bytes.unshift(v % 128); v = Math.floor(v / 128); } while (v > 0);
      for (let i = 0; i < bytes.length - 1; i++) bytes[i] += 128;
      out.push(...bytes);
    }
    return out;
  }
  let acc = 0;
  for (const b of values) {
    acc = acc * 128 + (b % 128);
    if (b < 128) { out.push(acc); acc = 0; }
  }
  return out;
}
