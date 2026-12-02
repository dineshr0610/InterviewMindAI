interface CacheOptions {
  ttlMs: number;
  swrMs: number;
  now: () => number;
}

// independent approach: a generation counter per key decides whether a finished request may be stored
function createQueryCache<T>(fetchJson: (key: string) => Promise<T>, { ttlMs, swrMs, now }: CacheOptions) {
  const store: Record<string, { value: T; at: number }> = Object.create(null);
  const pending: Record<string, { gen: number; p: Promise<T> }> = Object.create(null);
  const generation: Record<string, number> = Object.create(null);

  const launch = (key: string): Promise<T> => {
    const gen = generation[key] ?? 0;
    const p = (async () => {
      try {
        const value = await fetchJson(key);
        if ((generation[key] ?? 0) === gen) store[key] = { value, at: now() };
        return value;
      } finally {
        if (pending[key] !== undefined && pending[key].p === p) delete pending[key];
      }
    })();
    pending[key] = { gen, p };
    return p;
  };

  return {
    get(key: string): Promise<T> {
      const hit = store[key];
      const age = hit === undefined ? Infinity : now() - hit.at;
      if (hit !== undefined && age <= ttlMs) return Promise.resolve(hit.value);
      if (hit !== undefined && age <= ttlMs + swrMs) {
        if (pending[key] === undefined) launch(key).catch(() => undefined);
        return Promise.resolve(hit.value);
      }
      return pending[key] !== undefined ? pending[key].p : launch(key);
    },
    peek(key: string): T | undefined {
      return store[key]?.value;
    },
    invalidate(prefix: string): void {
      for (const k of Object.keys(store)) if (k.startsWith(prefix)) delete store[k];
      for (const k of Object.keys(pending)) {
        if (k.startsWith(prefix)) {
          generation[k] = (generation[k] ?? 0) + 1;
          delete pending[k];
        }
      }
    },
  };
}
