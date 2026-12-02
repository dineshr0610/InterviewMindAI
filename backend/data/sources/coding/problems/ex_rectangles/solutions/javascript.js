function rectangles(strings) {
  // scan row pairs: for each top row find spans of top edges, then extend downward
  const R = strings.length;
  let count = 0;
  for (let top = 0; top < R; top++) {
    const line = strings[top];
    for (let l = 0; l < line.length; l++) {
      if (line[l] !== "+") continue;
      for (let r = l + 1; r < line.length; r++) {
        const ch = line[r];
        if (ch !== "+" && ch !== "-") break;
        if (ch !== "+") continue;
        // top edge l..r valid; walk down
        for (let b = top + 1; b < R; b++) {
          const L = strings[b][l], Rc = strings[b][r];
          if ((L !== "|" && L !== "+") || (Rc !== "|" && Rc !== "+")) break;
          if (L === "+" && Rc === "+") {
            let ok = true;
            for (let k = l; k <= r; k++) if (strings[b][k] !== "-" && strings[b][k] !== "+") { ok = false; break; }
            if (ok) count++;
          }
        }
      }
    }
  }
  return count;
}
