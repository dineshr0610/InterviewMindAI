function slidingWindowCounter(limit, window, clients, timestamps) {
  const state = new Map();
  return clients.map((client, i) => {
    const t = timestamps[i];
    const index = Math.floor(t / window);
    let s = state.get(client);
    if (!s) { s = { index, cur: 0, prev: 0 }; state.set(client, s); }
    else if (index === s.index + 1) { s.prev = s.cur; s.cur = 0; s.index = index; }
    else if (index > s.index + 1) { s.prev = 0; s.cur = 0; s.index = index; }
    const elapsed = t - index * window;
    const ok = s.prev * (window - elapsed) + s.cur * window < limit * window;
    if (ok) s.cur++;
    return ok;
  });
}
