function parseQuery(query: string): any {
  const isHex = (c: string): boolean => /^[0-9a-fA-F]$/.test(c);
  const encoder = new TextEncoder();
  const decoder = new TextDecoder("utf-8");
  const decode = (text: string): string => {
    text = text.split("+").join(" ");
    const bytes: number[] = [];
    let i = 0;
    while (i < text.length) {
      if (text[i] === "%" && i + 2 < text.length && isHex(text[i + 1]) && isHex(text[i + 2])) {
        bytes.push(parseInt(text.slice(i + 1, i + 3), 16));
        i += 3;
      } else {
        const s = String.fromCodePoint(text.codePointAt(i) as number);
        encoder.encode(s).forEach((b) => bytes.push(b));
        i += s.length;
      }
    }
    return decoder.decode(new Uint8Array(bytes));
  };
  if (query.startsWith("?")) query = query.slice(1);
  const order: string[] = [];
  const values: Record<string, string[]> = {};
  const forced: Record<string, boolean> = {};
  for (const segment of query.split("&")) {
    if (segment === "") continue;
    const eq = segment.indexOf("=");
    let key = decode(eq === -1 ? segment : segment.slice(0, eq));
    const value = decode(eq === -1 ? "" : segment.slice(eq + 1));
    if (key.endsWith("[]")) {
      key = key.slice(0, -2);
      forced[key] = true;
    }
    if (key === "") continue;
    if (!Object.prototype.hasOwnProperty.call(values, key)) {
      values[key] = [];
      order.push(key);
    }
    values[key].push(value);
  }
  const result: Record<string, string | string[]> = {};
  for (const k of order) result[k] = values[k].length > 1 || forced[k] ? values[k] : values[k][0];
  return result;
}
