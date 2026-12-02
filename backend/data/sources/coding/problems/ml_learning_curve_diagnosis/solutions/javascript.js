function diagnoseLearningCurve(trainSizes, trainScores, valScores, target, maxGap, minGain) {
  const pts = trainSizes.map((s, i) => ({ s, tr: trainScores[i], va: valScores[i] })).sort((a, b) => a.s - b.s);
  const last = pts[pts.length - 1];
  const prev = pts.length > 1 ? pts[pts.length - 2] : null;
  const gain = prev ? last.va - prev.va : 0;
  if (last.tr < target) return "underfitting";
  if (last.tr - last.va > maxGap) return gain < minGain ? "overfitting" : "needs_more_data";
  return "good_fit";
}
