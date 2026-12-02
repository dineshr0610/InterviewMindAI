function idempotencyResults(window, requests) {
  const stored = new Map();
  return requests.map(([ts, key, fingerprint, status]) => {
    const t = Number(ts);
    if (key !== "") {
      const entry = stored.get(key);
      if (entry && t < entry.time + window) return entry.fingerprint === fingerprint ? "replay" : "conflict";
      stored.delete(key);
      if (Number(status) < 500) stored.set(key, { time: t, fingerprint });
    }
    return "process";
  });
}
