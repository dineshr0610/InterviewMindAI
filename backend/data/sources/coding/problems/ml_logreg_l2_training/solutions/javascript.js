function trainLogisticRegression(features, labels, learningRate, l2, epochs) {
  const n = features.length, d = features[0].length;
  const sig = (z) => (z >= 0 ? 1 / (1 + Math.exp(-z)) : Math.exp(z) / (1 + Math.exp(z)));
  const prob = (x, w, b) => sig(x.reduce((s, v, j) => s + v * w[j], 0) + b);
  let w = new Array(d).fill(0), b = 0;
  for (let e = 0; e < epochs; e++) {
    const g = features.map((x, i) => prob(x, w, b) - labels[i]);
    const gw = w.map((wj, j) => g.reduce((s, gi, i) => s + gi * features[i][j], 0) / n + l2 * wj);
    const gb = g.reduce((s, gi) => s + gi, 0) / n;
    w = w.map((wj, j) => wj - learningRate * gw[j]);
    b -= learningRate * gb;
  }
  let loss = 0;
  features.forEach((x, i) => {
    const p = Math.min(Math.max(prob(x, w, b), 1e-15), 1 - 1e-15);
    loss -= labels[i] === 1 ? Math.log(p) : Math.log(1 - p);
  });
  loss = loss / n + (l2 / 2) * w.reduce((s, v) => s + v * v, 0);
  return w.concat([b, loss]);
}
