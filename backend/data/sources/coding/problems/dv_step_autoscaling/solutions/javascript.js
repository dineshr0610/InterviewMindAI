function stepAutoscale(capacity, minSize, maxSize, cpu, cooldown) {
  const res = [];
  let lastChange = -Infinity;
  for (let m = 0; m < cpu.length; m++) {
    // Alarm windows are evaluated directly over the trailing datapoints.
    const tail = (k) => (m + 1 >= k ? cpu.slice(m + 1 - k, m + 1) : null);
    const hi = tail(3), lo = tail(5);
    const highAlarm = hi !== null && hi.every((x) => x > 70);
    const lowAlarm = lo !== null && lo.every((x) => x >= 0 && x < 30);
    let delta = 0;
    if (m - lastChange >= cooldown) {
      if (highAlarm) {
        const v = cpu[m];
        delta = v >= 95 ? 3 : v >= 85 ? 2 : 1;
      } else if (lowAlarm) delta = -1;
    }
    const target = Math.min(maxSize, Math.max(minSize, capacity + delta));
    if (target !== capacity) { capacity = target; lastChange = m; }
    res.push(capacity);
  }
  return res;
}
