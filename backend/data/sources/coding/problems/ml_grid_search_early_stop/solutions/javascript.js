function gridSearch(paramGrid, scores, patience, minDelta) {
  const names = Object.keys(paramGrid).sort();
  if (names.some((n) => paramGrid[n].length === 0)) return { best_params: null, best_score: null, evaluated: 0 };
  const idx = new Array(names.length).fill(0);
  let bestParams = null, bestScore = null, evaluated = 0, stale = 0;
  while (true) {
    const key = names.map((n, i) => n + "=" + paramGrid[n][idx[i]]).join(",");
    evaluated++;
    const s = Object.prototype.hasOwnProperty.call(scores, key) ? scores[key] : undefined;
    if (s !== undefined && (bestScore === null || s > bestScore + minDelta)) {
      bestScore = s; stale = 0;
      bestParams = {};
      names.forEach((n, i) => { bestParams[n] = paramGrid[n][idx[i]]; });
    } else if (patience > 0 && ++stale >= patience) break;
    let pos = names.length - 1;
    while (pos >= 0 && ++idx[pos] === paramGrid[names[pos]].length) { idx[pos] = 0; pos--; }
    if (pos < 0) break;
  }
  return { best_params: bestParams, best_score: bestScore, evaluated };
}
