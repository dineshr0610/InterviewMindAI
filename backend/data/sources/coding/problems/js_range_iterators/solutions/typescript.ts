// independent approach: hand-written iterator objects instead of generator methods
class Range implements Iterable<number> {
  readonly start: number;
  readonly end: number;
  readonly step: number;

  constructor(start: number, end: number, step: number = 1) {
    if (step === 0) throw new RangeError("step must not be 0");
    this.start = start;
    this.end = end;
    this.step = step;
  }

  get size(): number {
    let n = 0;
    const span = this.end - this.start;
    if (span !== 0 && Math.sign(span) === Math.sign(this.step)) {
      n = Math.floor((Math.abs(span) - 1) / Math.abs(this.step)) + 1;
    }
    return n;
  }

  includes(x: number): boolean {
    const offset = x - this.start;
    if (offset % this.step !== 0) return false;
    const idx = offset / this.step;
    return idx >= 0 && idx <= this.size - 1;
  }

  [Symbol.iterator](): Iterator<number> {
    let index = 0;
    const total = this.size;
    const { start, step } = this;
    return {
      next: (): IteratorResult<number> =>
        index < total ? { value: start + step * index++, done: false } : { value: undefined, done: true },
    };
  }
}

function take<T>(iterable: Iterable<T>, n: number): IterableIterator<T> {
  let source: Iterator<T> | null = null;
  let left = n;
  const self: IterableIterator<T> = {
    [Symbol.iterator]() { return self; },
    next(): IteratorResult<T> {
      if (left <= 0) {
        if (source && typeof source.return === "function") source.return();
        source = null;
        return { value: undefined, done: true };
      }
      if (!source) source = iterable[Symbol.iterator]();
      const r = source.next();
      if (r.done) { left = 0; source = null; return { value: undefined, done: true }; }
      left -= 1;
      if (left === 0) {
        if (typeof source.return === "function") source.return();
        source = null;
      }
      return { value: r.value, done: false };
    },
    return(): IteratorResult<T> {
      if (source && typeof source.return === "function") source.return();
      source = null;
      left = 0;
      return { value: undefined, done: true };
    },
  } as IterableIterator<T>;
  return self;
}

function* chunk<T>(iterable: Iterable<T>, size: number): Generator<T[]> {
  if (!(Number.isInteger(size) && size > 0)) throw new RangeError("bad size");
  const it = iterable[Symbol.iterator]();
  try {
    while (true) {
      const group: T[] = [];
      while (group.length < size) {
        const r = it.next();
        if (r.done) {
          if (group.length > 0) yield group;
          return;
        }
        group.push(r.value);
      }
      yield group;
    }
  } finally {
    if (typeof it.return === "function") it.return();
  }
}
