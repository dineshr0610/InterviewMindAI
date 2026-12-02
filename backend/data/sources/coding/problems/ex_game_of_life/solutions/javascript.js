function tick(matrix) {
  // in-place two-bit encoding on a copy: bit0 = current, bit1 = next
  const g = matrix.map((r) => r.slice());
  const R = g.length;
  for (let r = 0; r < R; r++) for (let c = 0; c < g[r].length; c++) {
    let n = 0;
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      if (!dr && !dc) continue;
      const rr = r + dr, cc = c + dc;
      if (rr >= 0 && rr < R && cc >= 0 && cc < g[rr].length) n += g[rr][cc] & 1;
    }
    if ((g[r][c] & 1) ? (n === 2 || n === 3) : n === 3) g[r][c] |= 2;
  }
  return g.map((row) => row.map((v) => v >> 1));
}
