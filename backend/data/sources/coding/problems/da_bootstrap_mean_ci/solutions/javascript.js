function bootstrapMeanCi(values, resamples, seed, confidence) {
  const n = values.length;
  let state = seed;
  const means = new Array(resamples);
  for (let b = 0; b < resamples; b++) {
    let total = 0;
    for (let i = 0; i < n; i++) {
      state = (state * 48271) % 2147483647;
      total += values[state % n];
    }
    means[b] = total / n;
  }
  means.sort((x, y) => x - y);
  const tail = Math.floor(((100 - confidence) * resamples) / 200);
  return [means[tail], means[resamples - 1 - tail]];
}
