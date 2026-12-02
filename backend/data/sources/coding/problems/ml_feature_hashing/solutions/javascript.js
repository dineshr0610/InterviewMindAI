function hashFeatures(rows, nBuckets) {
  const enc = new TextEncoder();
  return rows.map((row) => {
    const vec = new Array(nBuckets).fill(0);
    for (const tok of row) {
      let h = 2166136261;
      for (const b of enc.encode(tok)) h = Math.imul(h ^ b, 16777619) >>> 0;
      vec[h % nBuckets] += h >>> 31 ? -1 : 1;
    }
    return vec;
  });
}
