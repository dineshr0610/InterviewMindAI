function linregGradientDescent(features, targets, weights, bias, learningRate, epochs) {
  let w = weights.slice();
  let b = bias;
  const n = features.length;
  if (n === 0) return w.concat([b]);
  for (let e = 0; e < epochs; e++) {
    const residuals = features.map((x, i) => x.reduce((s, v, j) => s + v * w[j], b) - targets[i]);
    const gw = w.map((_, j) => (2 / n) * residuals.reduce((s, r, i) => s + r * features[i][j], 0));
    const gb = (2 / n) * residuals.reduce((s, r) => s + r, 0);
    w = w.map((v, j) => v - learningRate * gw[j]);
    b = b - learningRate * gb;
  }
  return w.concat([b]);
}
