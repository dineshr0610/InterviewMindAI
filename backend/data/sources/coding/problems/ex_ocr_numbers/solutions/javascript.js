function convert(rows) {
  if (rows.length % 4 !== 0) return "error: Number of input lines is not a multiple of four";
  for (const r of rows) if (r.length % 3 !== 0) return "error: Number of input columns is not a multiple of three";
  // reference strip, parsed rather than hard-coded block by block
  const strip = [
    " _     _  _     _  _  _  _  _ ",
    "| |  | _| _||_||_ |_   ||_||_|",
    "|_|  ||_  _|  | _||_|  ||_| _|",
    "                              ",
  ];
  const block = (lines, i) => lines.map((l) => l.substr(i * 3, 3)).join("\n");
  const table = new Map();
  for (let d = 0; d < 10; d++) table.set(block(strip, d), String(d));
  const out = [];
  for (let t = 0; t < rows.length; t += 4) {
    const band = rows.slice(t, t + 4);
    let s = "";
    for (let i = 0; i < band[0].length / 3; i++) s += table.get(block(band, i)) || "?";
    out.push(s);
  }
  return out.join(",");
}
