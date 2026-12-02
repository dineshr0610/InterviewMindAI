type FetchFn<T> = (url: string, init: { signal: AbortSignal }) => Promise<T>;
interface Timers {
  setTimeout(cb: () => void, ms: number): number;
  clearTimeout(id: number): void;
}

class TimeoutError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "TimeoutError";
  }
}

// independent approach: race three promises and clean up in a finally()
async function fetchWithTimeout<T>(fetchFn: FetchFn<T>, url: string, options: { timeoutMs: number; signal?: AbortSignal }, timers: Timers): Promise<T> {
  const outer = options.signal;
  if (outer?.aborted) throw outer.reason;
  const internal = new AbortController();
  let timer: number | undefined;
  let listener: (() => void) | undefined;
  const timeout = new Promise<never>((_, reject) => {
    timer = timers.setTimeout(() => {
      timer = undefined;
      const err = new TimeoutError(`${url} timed out after ${options.timeoutMs}ms`);
      internal.abort(err);
      reject(err);
    }, options.timeoutMs);
  });
  const callerAbort = new Promise<never>((_, reject) => {
    if (!outer) return;
    listener = () => {
      internal.abort(outer.reason);
      reject(outer.reason);
    };
    outer.addEventListener("abort", listener);
  });
  const request = new Promise<T>((resolve, reject) => {
    try {
      fetchFn(url, { signal: internal.signal }).then(resolve, reject);
    } catch (e) {
      reject(e);
    }
  });
  timeout.catch(() => undefined);
  callerAbort.catch(() => undefined);
  try {
    return await new Promise<T>((resolve, reject) => {
      for (const p of [request, timeout, callerAbort]) (p as Promise<T>).then(resolve, reject);
    });
  } finally {
    if (timer !== undefined) timers.clearTimeout(timer);
    if (outer && listener) outer.removeEventListener("abort", listener);
  }
}
