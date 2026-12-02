// independent approach: each batch is an object with one shared deferred promise; the
// chain of batches is serialised through a "tail" promise
function createBatcher<T, R>(flush: (batch: T[]) => R | PromiseLike<R>): { add(item: T): Promise<R> } {
  type Batch = { items: T[]; promise: Promise<R>; resolve: (v: R) => void; reject: (e: unknown) => void };
  let open: Batch | null = null;
  let running = false;
  const waiting: Batch[] = [];

  const newBatch = (): Batch => {
    let resolve!: (v: R) => void;
    let reject!: (e: unknown) => void;
    const promise = new Promise<R>((res, rej) => { resolve = res; reject = rej; });
    return { items: [], promise, resolve, reject };
  };

  const kick = (): void => {
    if (running || waiting.length === 0) return;
    running = true;
    Promise.resolve().then(execute);
  };

  const execute = (): void => {
    const batch = waiting.shift()!;
    if (open === batch) open = null;
    let out: R | PromiseLike<R>;
    try {
      out = flush(batch.items.slice());
    } catch (e) {
      batch.reject(e);
      running = false;
      kick();
      return;
    }
    const thenable = out !== null && (typeof out === "object" || typeof out === "function") && typeof (out as any).then === "function";
    if (!thenable) {
      batch.resolve(out as R);
      running = false;
      kick();
      return;
    }
    (out as PromiseLike<R>).then(
      (v) => { batch.resolve(v); running = false; kick(); },
      (e) => { batch.reject(e); running = false; kick(); },
    );
  };

  return {
    add(item: T): Promise<R> {
      if (open === null) {
        open = newBatch();
        waiting.push(open);
      }
      open.items.push(item);
      const p = open.promise;
      kick();
      return p;
    },
  };
}
