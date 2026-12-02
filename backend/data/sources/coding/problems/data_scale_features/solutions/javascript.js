function scaleFeatures(values, method) {
  const n = values.length;
  if (n === 0) return [];
  if (method === "minmax") {
    const lo = Math.min(...values), hi = Math.max(...values);
    if (hi === lo) return values.map(() => 0);
    return values.map((v) => (v - lo) / (hi - lo));
  }
  if (values.every((v) => v === values[0])) return values.map(() => 0);
  const mean = values.reduce((a, b) => a + b, 0) / n;
  const std = Math.sqrt(values.reduce((a, v) => a + (v - mean) * (v - mean), 0) / n);
  return values.map((v) => (v - mean) / std);
}
