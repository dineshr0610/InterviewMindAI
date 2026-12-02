type FetchFn<T> = (url: string, init: { signal: AbortSignal }) => Promise<T>;

// independent approach: a generation counter plus the signal's own abort event for early rejection
function createLatestFetcher<T>(fetchFn: FetchFn<T>): { request(url: string): Promise<T>; cancel(): void } {
  let generation = 0;
  let controller: AbortController | null = null;

  const stop = () => {
    if (controller !== null) {
      const c = controller;
      controller = null;
      c.abort();
    }
  };

  return {
    request(url: string): Promise<T> {
      stop();
      const mine = ++generation;
      const ctrl = new AbortController();
      controller = ctrl;
      const superseded = new Promise<never>((_, reject) => {
        ctrl.signal.addEventListener("abort", () => {
          const err = new Error("aborted");
          err.name = "AbortError";
          reject(err);
        }, { once: true });
      });
      const work = (async () => {
        const value = await fetchFn(url, { signal: ctrl.signal });
        return value;
      })();
      const settledWork = work.then(
        (v) => {
          if (generation !== mine || ctrl.signal.aborted) return superseded;
          controller = null;
          return v;
        },
        (e) => {
          if (generation !== mine || ctrl.signal.aborted) return superseded;
          controller = null;
          throw e;
        },
      );
      return new Promise<T>((resolve, reject) => {
        superseded.then(resolve, reject);
        settledWork.then(resolve, reject);
      });
    },
    cancel(): void {
      stop();
    },
  };
}
