function hallucinationMetrics(responses, minChars) {
  const union = (iv) => {
    iv.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let total = 0, cs = null, ce = null;
    for (const [s, e] of iv) {
      if (ce === null || s > ce) { if (ce !== null) total += ce - cs; cs = s; ce = e; }
      else ce = Math.max(ce, e);
    }
    if (ce !== null) total += ce - cs;
    return total;
  };
  const per = [], fracs = [];
  let halluc = 0, totU = 0, totL = 0;
  for (const r of responses) {
    const L = r.length, unsup = [], all = [];
    for (const [start, end, label] of r.spans) {
      const s = Math.max(start, 0), e = Math.min(end, L);
      if (s >= e || (label !== "supported" && label !== "unsupported")) continue;
      all.push([s, e]);
      if (label === "unsupported") unsup.push([s, e]);
    }
    const u = union(unsup), n = L - union(all);
    if (L > 0) { per.push([u / L, n / L]); fracs.push(u / L); } else per.push([0, 0]);
    if (u >= minChars) halluc++;
    totU += u; totL += L;
  }
  return {
    per_response: per,
    hallucinated: halluc,
    response_rate: responses.length ? halluc / responses.length : 0,
    micro: totL ? totU / totL : 0,
    macro: fracs.length ? fracs.reduce((a, b) => a + b, 0) / fracs.length : 0,
  };
}
