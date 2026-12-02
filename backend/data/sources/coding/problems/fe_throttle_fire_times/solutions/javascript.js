function throttleFireTimes(events, interval) {
  const fires = [];
  let windowEnd = null;
  let pending = false;
  for (const t of events) {
    if (pending && windowEnd <= t) {
      fires.push(windowEnd);
      windowEnd += interval;
      pending = false;
    }
    if (windowEnd === null || t >= windowEnd) {
      fires.push(t);
      windowEnd = t + interval;
    } else {
      pending = true;
    }
  }
  if (pending) fires.push(windowEnd);
  return fires;
}
