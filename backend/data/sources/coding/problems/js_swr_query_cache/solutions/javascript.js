function createQueryCache(fetchJson, { ttlMs, swrMs, now }) {
  const entries = new Map();
  const inflight = new Map();
  const start = (key) => {
    const rec = { invalidated: false, promise: null };
    rec.promise = Promise.resolve()
      .then(() => fetchJson(key))
      .then(
        (data) => {
          if (!rec.invalidated) entries.set(key, { data, fetchedAt: now() });
          if (inflight.get(key) === rec) inflight.delete(key);
          return data;
        },
        (err) => {
          if (inflight.get(key) === rec) inflight.delete(key);
          throw err;
        },
      );
    inflight.set(key, rec);
    return rec;
  };
  return {
    get(key) {
      const e = entries.get(key);
      if (e) {
        const age = now() - e.fetchedAt;
        if (age <= ttlMs) return Promise.resolve(e.data);
        if (age <= ttlMs + swrMs) {
          if (!inflight.has(key)) start(key).promise.catch(() => {});
          return Promise.resolve(e.data);
        }
      }
      const running = inflight.get(key);
      return (running || start(key)).promise;
    },
    peek(key) {
      const e = entries.get(key);
      return e ? e.data : undefined;
    },
    invalidate(prefix) {
      for (const k of [...entries.keys()]) if (k.startsWith(prefix)) entries.delete(k);
      for (const [k, rec] of [...inflight]) {
        if (k.startsWith(prefix)) {
          rec.invalidated = true;
          inflight.delete(k);
        }
      }
    },
  };
}
