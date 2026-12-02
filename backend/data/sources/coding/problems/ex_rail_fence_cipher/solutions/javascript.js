function railFence(mode, text, rails) {
  // simulate the zig-zag walk explicitly
  const n = text.length;
  const railOf = [];
  let r = 0, dir = 1;
  for (let i = 0; i < n; i++) {
    railOf.push(r);
    if (r === 0) dir = 1; else if (r === rails - 1) dir = -1;
    r += dir;
  }
  if (mode === "encode") {
    const rows = Array.from({ length: rails }, () => []);
    for (let i = 0; i < n; i++) rows[railOf[i]].push(text[i]);
    return rows.map((x) => x.join("")).join("");
  }
  const counts = new Array(rails).fill(0);
  for (const x of railOf) counts[x]++;
  const rows = [];
  let p = 0;
  for (let k = 0; k < rails; k++) { rows.push(text.slice(p, p + counts[k]).split("")); p += counts[k]; }
  const ptr = new Array(rails).fill(0);
  let out = "";
  for (let i = 0; i < n; i++) out += rows[railOf[i]][ptr[railOf[i]]++];
  return out;
}
