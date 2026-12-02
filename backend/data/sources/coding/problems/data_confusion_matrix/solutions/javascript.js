function confusionMatrix(yTrue, yPred, classes) {
  const index = new Map(classes.map((c, i) => [c, i]));
  const k = classes.length;
  const matrix = Array.from({ length: k }, () => new Array(k).fill(0));
  for (let i = 0; i < yTrue.length; i++) {
    const a = index.get(yTrue[i]);
    const b = index.get(yPred[i]);
    if (a !== undefined && b !== undefined) matrix[a][b]++;
  }
  return matrix;
}
