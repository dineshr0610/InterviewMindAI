function timeSeriesSplits(nSamples, nSplits, testSize, gap, maxTrainSize) {
  if (nSplits < 1 || testSize < 1 || gap < 0) return [];
  const splits = [];
  for (let i = 0; i < nSplits; i++) {
    const testStart = nSamples - (nSplits - i) * testSize;
    const trainEnd = testStart - gap;
    if (trainEnd <= 0) return [];
    const trainStart = maxTrainSize > 0 ? Math.max(0, trainEnd - maxTrainSize) : 0;
    splits.push([trainStart, trainEnd, testStart, testStart + testSize]);
  }
  return splits;
}
