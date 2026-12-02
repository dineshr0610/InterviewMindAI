function breaker(window, minCalls, threshold, openMs, probes, calls) {
  let state = 'closed', opened = 0, okProbes = 0, fails = 0;
  const ring = [];
  let head = 0;
  const out = [];
  for (const [ts, outcome] of calls) {
    const t = Number(ts);
    if (state === 'open' && t >= opened + openMs) { state = 'half-open'; okProbes = 0; }
    if (state === 'open') { out.push('reject open'); continue; }
    if (state === 'half-open') {
      if (outcome === 'fail') { state = 'open'; opened = t; }
      else if (++okProbes === probes) { state = 'closed'; ring.length = 0; head = 0; fails = 0; }
      out.push('probe ' + state);
      continue;
    }
    ring.push(outcome);
    if (outcome === 'fail') fails++;
    if (ring.length - head > window) { if (ring[head] === 'fail') fails--; head++; }
    const size = ring.length - head;
    if (size >= minCalls && 100 * fails >= threshold * size) { state = 'open'; opened = t; }
    out.push('pass ' + state);
  }
  return out;
}
