function parseQuery(query) {
  const isHex = (c) => /^[0-9a-fA-F]$/.test(c);
  const decode = (text) => {
    text = text.split("+").join(" ");
    const bytes = [];
    let i = 0;
    while (i < text.length) {
      if (text[i] === "%" && i + 2 < text.length && isHex(text[i + 1]) && isHex(text[i + 2])) {
        bytes.push(parseInt(text.slice(i + 1, i + 3), 16));
        i += 3;
      } else {
        const s = String.fromCodePoint(text.codePointAt(i));
        for (const b of Buffer.from(s, "utf8")) bytes.push(b);
        i += s.length;
      }
    }
    return Buffer.from(bytes).toString("utf8");
  };
  if (query.startsWith("?")) query = query.slice(1);
  const values = new Map();
  const forced = new Set();
  for (const segment of query.split("&")) {
    if (segment === "") continue;
    const eq = segment.indexOf("=");
    let key = decode(eq === -1 ? segment : segment.slice(0, eq));
    const value = decode(eq === -1 ? "" : segment.slice(eq + 1));
    if (key.endsWith("[]")) {
      key = key.slice(0, -2);
      forced.add(key);
    }
    if (key === "") continue;
    if (!values.has(key)) values.set(key, []);
    values.get(key).push(value);
  }
  const result = {};
  for (const [k, v] of values) result[k] = v.length > 1 || forced.has(k) ? v : v[0];
  return result;
}
