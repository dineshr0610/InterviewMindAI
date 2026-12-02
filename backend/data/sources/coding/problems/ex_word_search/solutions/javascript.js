function search(grid, words) {
  // build every line (row, column, diagonal) in both directions with coordinates and use indexOf
  const R = grid.length, C = R ? grid[0].length : 0;
  const lines = [];
  const addLine = (cells) => {
    if (!cells.length) return;
    lines.push({ s: cells.map(([r, c]) => grid[r][c]).join(""), cells });
    const rev = cells.slice().reverse();
    lines.push({ s: rev.map(([r, c]) => grid[r][c]).join(""), cells: rev });
  };
  for (let r = 0; r < R; r++) addLine(Array.from({ length: C }, (_, c) => [r, c]));
  for (let c = 0; c < C; c++) addLine(Array.from({ length: R }, (_, r) => [r, c]));
  for (let d = -(R - 1); d < C; d++) {
    const a = [], b = [];
    for (let r = 0; r < R; r++) {
      const c1 = r + d; if (c1 >= 0 && c1 < C) a.push([r, c1]);
      const c2 = (C - 1 - d) - r; if (c2 >= 0 && c2 < C) b.push([r, c2]);
    }
    addLine(a); addLine(b);
  }
  return words.map((w) => {
    for (const ln of lines) {
      const k = ln.s.indexOf(w);
      if (k >= 0) {
        const [sr, sc] = ln.cells[k], [er, ec] = ln.cells[k + w.length - 1];
        return [sc + 1, sr + 1, ec + 1, er + 1];
      }
    }
    return [];
  });
}
