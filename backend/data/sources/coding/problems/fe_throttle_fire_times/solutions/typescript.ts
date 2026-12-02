function throttleFireTimes(events: number[], interval: number): number[] {
  const fires: number[] = [];
  let windowEnd: number | null = null;
  let pending = false;
  for (const t of events) {
    if (pending && windowEnd !== null && windowEnd <= t) {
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
  if (pending && windowEnd !== null) fires.push(windowEnd);
  return fires;
}
