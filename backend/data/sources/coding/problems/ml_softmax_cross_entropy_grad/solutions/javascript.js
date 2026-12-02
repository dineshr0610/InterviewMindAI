function softmaxCrossEntropy(logits, labels) {
  let m = 0;
  for (const y of labels) if (y !== -1) m++;
  let loss = 0;
  const grad = logits.map((row, i) => {
    if (labels[i] === -1) return row.map(() => 0);
    const mx = Math.max(...row);
    const lse = mx + Math.log(row.reduce((s, v) => s + Math.exp(v - mx), 0));
    loss += lse - row[labels[i]];
    return row.map((v, c) => (Math.exp(v - lse) - (c === labels[i] ? 1 : 0)) / m);
  });
  return { loss: m === 0 ? 0 : loss / m, grad };
}
