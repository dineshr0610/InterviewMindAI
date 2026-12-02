function affine(mode, phrase, a, b) {
  const gcd = (x, y) => (y === 0 ? x : gcd(y, x % y));
  if (gcd(a, 26) !== 1) return "error: a and m must be coprime.";
  let inv = 1;
  while ((a * inv) % 26 !== 1) inv++;
  const mod = (x) => ((x % 26) + 26) % 26;
  let s = "";
  for (const ch of phrase.toLowerCase()) {
    if (ch >= "0" && ch <= "9") s += ch;
    else if (ch >= "a" && ch <= "z") {
      const i = ch.charCodeAt(0) - 97;
      s += String.fromCharCode(97 + (mode === "encode" ? mod(a * i + b) : mod(inv * (i - b))));
    }
  }
  if (mode !== "encode") return s;
  const parts = s.match(/.{1,5}/g);
  return parts ? parts.join(" ") : "";
}
