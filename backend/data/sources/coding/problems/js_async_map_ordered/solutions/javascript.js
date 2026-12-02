async function* mapOrdered(source, fn, concurrency) {
  if (!Number.isInteger(concurrency) || concurrency < 1) throw new RangeError("concurrency must be >= 1");
  const it = typeof source[Symbol.asyncIterator] === "function" ? source[Symbol.asyncIterator]() : source[Symbol.iterator]();
  const window = [];
  let exhausted = false;
  let index = 0;
  try {
    while (true) {
      while (!exhausted && window.length < concurrency) {
        const r = await it.next();
        if (r.done) { exhausted = true; break; }
        let p;
        try {
          p = Promise.resolve(fn(r.value, index++));
        } catch (e) {
          p = Promise.reject(e);
        }
        p.catch(() => {});
        window.push(p);
      }
      if (window.length === 0) return;
      yield await window.shift();
    }
  } finally {
    if (!exhausted && typeof it.return === "function") await it.return();
  }
}
