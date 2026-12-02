function stratifiedKfold(labels, k) {
  const n = labels.length;
  if (k < 2 || k > n) return [];
  const order = [...Array(n).keys()].sort((a, b) =>
    labels[a] < labels[b] ? -1 : labels[a] > labels[b] ? 1 : a - b);
  const fold = new Array(n);
  order.forEach((idx, c) => { fold[idx] = c % k; });
  const folds = Array.from({ length: k }, () => []);
  for (let i = 0; i < n; i++) folds[fold[i]].push(i);
  return folds;
}
