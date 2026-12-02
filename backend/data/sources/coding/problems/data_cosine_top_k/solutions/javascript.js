function cosineTopK(query, docs, k) {
  const norm = (v) => Math.sqrt(v.reduce((a, x) => a + x * x, 0));
  const qn = norm(query);
  const scored = docs.map((doc, i) => {
    const dn = norm(doc);
    let dot = 0;
    for (let t = 0; t < query.length; t++) dot += query[t] * doc[t];
    return [qn > 0 && dn > 0 ? dot / (qn * dn) : 0, i];
  });
  scored.sort((a, b) => (Math.abs(a[0] - b[0]) > 1e-9 ? b[0] - a[0] : a[1] - b[1]));
  return scored.slice(0, k).map((s) => s[1]);
}
