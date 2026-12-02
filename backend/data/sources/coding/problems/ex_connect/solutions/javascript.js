function winner(board) {
  const g = board.map((r) => r.split(" ").filter((x) => x.length));
  const R = g.length, C = g[0].length;
  // union-find with 4 virtual nodes: top, bottom, left, right
  const N = R * C, TOP = N, BOT = N + 1, LEFT = N + 2, RIGHT = N + 3;
  const p = Array.from({ length: N + 4 }, (_, i) => i);
  const find = (x) => (p[x] === x ? x : (p[x] = find(p[x])));
  const uni = (a, b) => { p[find(a)] = find(b); };
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    const v = g[r][c];
    if (v === ".") continue;
    const id = r * C + c;
    if (v === "O") { if (r === 0) uni(id, TOP); if (r === R - 1) uni(id, BOT); }
    if (v === "X") { if (c === 0) uni(id, LEFT); if (c === C - 1) uni(id, RIGHT); }
    for (const [dr, dc] of [[0, 1], [1, -1], [1, 0]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < R && nc >= 0 && nc < C && g[nr][nc] === v) uni(id, nr * C + nc);
    }
  }
  if (find(TOP) === find(BOT)) return "O";
  if (find(LEFT) === find(RIGHT)) return "X";
  return "";
}
