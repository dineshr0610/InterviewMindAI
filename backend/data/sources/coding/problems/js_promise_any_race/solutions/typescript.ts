// independent approach: a settled flag and async wrappers instead of relying on "settle once"
function promiseAny<T>(iterable: Iterable<T | PromiseLike<T>>): Promise<T> {
  const list = [...iterable];
  return new Promise<T>((resolve, reject) => {
    let done = false;
    let rejectedCount = 0;
    const reasons: unknown[] = list.map(() => undefined);
    const finishIfAllRejected = () => {
      if (!done && rejectedCount === list.length) {
        done = true;
        reject(new AggregateError(reasons, "All promises were rejected"));
      }
    };
    list.forEach(async (item, index) => {
      try {
        const value = await item;
        if (!done) {
          done = true;
          resolve(value);
        }
      } catch (reason) {
        reasons[index] = reason;
        rejectedCount += 1;
        finishIfAllRejected();
      }
    });
    finishIfAllRejected();
  });
}

function promiseRace<T>(iterable: Iterable<T | PromiseLike<T>>): Promise<T> {
  const list = [...iterable];
  return new Promise<T>((resolve, reject) => {
    let done = false;
    for (const item of list) {
      (async () => {
        try {
          const v = await item;
          if (!done) { done = true; resolve(v); }
        } catch (e) {
          if (!done) { done = true; reject(e); }
        }
      })();
    }
  });
}
