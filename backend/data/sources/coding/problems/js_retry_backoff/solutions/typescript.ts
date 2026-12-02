interface RetryOptions {
  retries: number;
  baseMs: number;
  factor?: number;
  maxMs?: number;
  shouldRetry?: (err: any, attempt: number) => boolean;
  sleep: (ms: number) => Promise<void>;
  signal?: AbortSignal;
}

// independent approach: promise chaining with recursion instead of a loop with await
function retry<T>(task: (attempt: number) => Promise<T> | T, options: RetryOptions): Promise<T> {
  const factor = options.factor ?? 2;
  const cap = options.maxMs ?? Number.POSITIVE_INFINITY;
  const allowed = options.shouldRetry ?? (() => true);
  const aborted = () => options.signal !== undefined && options.signal.aborted;

  const attemptAt = (n: number): Promise<T> => {
    if (aborted()) return Promise.reject(options.signal!.reason);
    let started: Promise<T>;
    try {
      started = Promise.resolve(task(n));
    } catch (e) {
      started = Promise.reject(e);
    }
    return started.catch((err: any) => {
      const retryIndex = n;
      if (retryIndex > options.retries || !allowed(err, n)) return Promise.reject(err);
      let delay = options.baseMs * Math.pow(factor, retryIndex - 1);
      if (err !== null && err !== undefined && typeof err.retryAfterMs === "number") delay = err.retryAfterMs;
      if (delay > cap) delay = cap;
      return options.sleep(delay).then(() => {
        if (aborted()) return Promise.reject(options.signal!.reason);
        return attemptAt(n + 1);
      });
    });
  };
  return attemptAt(1);
}
