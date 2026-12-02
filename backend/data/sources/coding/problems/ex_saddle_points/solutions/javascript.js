function saddlePoints(matrix) {
  const out = [];
  for (let i = 0; i < matrix.length; i++) {
    for (let j = 0; j < matrix[i].length; j++) {
      const v = matrix[i][j];
      let ok = matrix[i].every((x) => x <= v);
      for (let k = 0; ok && k < matrix.length; k++) if (matrix[k][j] < v) ok = false;
      if (ok) out.push([i + 1, j + 1]);
    }
  }
  return out;
}
