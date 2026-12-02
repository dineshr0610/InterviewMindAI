function earlyStopping(valLosses, patience, minDelta) {
  let best = Infinity, bestEpoch = 0, wait = 0;
  for (let e = 1; e <= valLosses.length; e++) {
    if (e === 1 || valLosses[e - 1] < best - minDelta) { best = valLosses[e - 1]; bestEpoch = e; wait = 0; }
    else if (++wait >= patience) return [e, bestEpoch];
  }
  return [valLosses.length, bestEpoch];
}
