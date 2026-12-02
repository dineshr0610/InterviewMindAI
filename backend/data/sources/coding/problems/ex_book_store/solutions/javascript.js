function total(basket) {
  // greedy largest groups, then replace each (5,3) pair with (4,4)
  const counts = [0, 0, 0, 0, 0];
  for (const b of basket) counts[b - 1]++;
  const groups = [0, 0, 0, 0, 0, 0];
  for (;;) {
    const k = counts.filter((c) => c > 0).length;
    if (k === 0) break;
    groups[k]++;
    for (let i = 0; i < 5; i++) if (counts[i] > 0) counts[i]--;
  }
  const swap = Math.min(groups[5], groups[3]);
  groups[5] -= swap; groups[3] -= swap; groups[4] += 2 * swap;
  const price = [0, 800, 1520, 2160, 2560, 3000];
  let sum = 0;
  for (let k = 1; k <= 5; k++) sum += groups[k] * price[k];
  return sum;
}
