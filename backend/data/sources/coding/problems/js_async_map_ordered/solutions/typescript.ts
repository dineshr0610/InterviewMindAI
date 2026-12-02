// independent approach: a hand-written async iterator object (no generator syntax)
function mapOrdered<T, R>(
  source: AsyncIterable<T> | Iterable<T>,
  fn: (item: T, index: number) => Promise<R> | R,
  concurrency: number,
): AsyncIterableIterator<R> {
  let iter: AsyncIterator<T> | Iterator<T> | null = null;
  const pending: Array<Promise<R>> = [];
  let sourceDone = false;
  let finished = false;
  let counter = 0;

  const closeSource = async () => {
    if (!sourceDone && iter && typeof iter.return === "function") {
      sourceDone = true;
      await iter.return();
    }
  };

  const self: AsyncIterableIterator<R> = {
    [Symbol.asyncIterator]() {
      return self;
    },
    async next(): Promise<IteratorResult<R>> {
      if (finished) return { value: undefined, done: true };
      if (!(Number.isInteger(concurrency) && concurrency >= 1)) {
        finished = true;
        throw new RangeError("concurrency must be >= 1");
      }
      if (iter === null) {
        const s = source as any;
        iter = s[Symbol.asyncIterator] ? s[Symbol.asyncIterator]() : s[Symbol.iterator]();
      }
      while (!sourceDone && pending.length < concurrency) {
        const step = await (iter as AsyncIterator<T>).next();
        if (step.done) {
          sourceDone = true;
          break;
        }
        const idx = counter++;
        const job = (async () => fn(step.value, idx))();
        job.then(undefined, () => undefined);
        pending.push(job);
      }
      if (pending.length === 0) {
        finished = true;
        return { value: undefined, done: true };
      }
      try {
        const value = await pending.shift()!;
        return { value, done: false };
      } catch (err) {
        finished = true;
        await closeSource();
        throw err;
      }
    },
    async return(): Promise<IteratorResult<R>> {
      if (!finished) {
        finished = true;
        await closeSource();
      }
      return { value: undefined, done: true };
    },
  };
  return self;
}
