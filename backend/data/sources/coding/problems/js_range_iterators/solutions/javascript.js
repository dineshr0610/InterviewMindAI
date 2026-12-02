class Range {
  constructor(start, end, step = 1) {
    if (step === 0) throw new RangeError("step must not be 0");
    this.start = start;
    this.end = end;
    this.step = step;
  }

  get size() {
    return Math.max(0, Math.ceil((this.end - this.start) / this.step));
  }

  includes(x) {
    const k = (x - this.start) / this.step;
    return Number.isInteger(k) && k >= 0 && k < this.size;
  }

  *[Symbol.iterator]() {
    const { start, end, step } = this;
    for (let v = start; step > 0 ? v < end : v > end; v += step) yield v;
  }
}

function* take(iterable, n) {
  if (n <= 0) return;
  let i = 0;
  for (const v of iterable) {
    yield v;
    if (++i >= n) return;
  }
}

function* chunk(iterable, size) {
  if (!Number.isInteger(size) || size <= 0) throw new RangeError("bad size");
  let buf = [];
  for (const v of iterable) {
    buf.push(v);
    if (buf.length === size) {
      yield buf;
      buf = [];
    }
  }
  if (buf.length) yield buf;
}
