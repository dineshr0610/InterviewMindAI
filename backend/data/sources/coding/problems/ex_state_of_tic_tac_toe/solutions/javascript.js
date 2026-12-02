function gamestate(board) {
  const cells = board.join("");
  const cnt = (p) => [...cells].filter((ch) => ch === p).length;
  const x = cnt("X"), o = cnt("O");
  if (o > x) return "error: Wrong turn order: O started";
  if (x > o + 1) return "error: Wrong turn order: X went twice";
  const lines = [[0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8], [0, 4, 8], [2, 4, 6]];
  const won = (p) => lines.some((l) => l.every((i) => cells[i] === p));
  const xw = won("X"), ow = won("O");
  const bad = "error: Impossible board: game should have ended after the game was won";
  if (xw && ow) return bad;
  if (xw) return x === o + 1 ? "win" : bad;
  if (ow) return x === o ? "win" : bad;
  return x + o === 9 ? "draw" : "ongoing";
}
