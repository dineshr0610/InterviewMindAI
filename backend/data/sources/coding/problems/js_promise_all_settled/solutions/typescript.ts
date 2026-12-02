type Settled<T> = { status: "fulfilled"; value: T } | { status: "rejected"; reason: unknown };

// independent approach: allSettled is built first with async functions; all is derived by
// racing a "first rejection" promise against the settled result
function promiseAllSettled<T>(iterable: Iterable<T | PromiseLike<T>>): Promise<Settled<T>[]> {
  const wrapped: Promise<Settled<T>>[] = [];
  for (const item of iterable) {
    wrapped.push((async (): Promise<Settled<T>> => {
      try {
        return { status: "fulfilled", value: await item };
      } catch (reason) {
        return { status: "rejected", reason };
      }
    })());
  }
  return (async () => {
    const out: Settled<T>[] = [];
    for (const w of wrapped) out.push(await w);
    return out;
  })();
}

function promiseAll<T>(iterable: Iterable<T | PromiseLike<T>>): Promise<T[]> {
  const list = [...iterable];
  return new Promise<T[]>((resolve, reject) => {
    for (const item of list) {
      (async () => { await item; })().catch(reject);
    }
    promiseAllSettled(list).then((records) => {
      const values: T[] = [];
      for (const r of records) {
        if (r.status === "rejected") return;
        values.push(r.value);
      }
      resolve(values);
    });
  });
}
