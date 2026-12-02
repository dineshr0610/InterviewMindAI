class MyPromise {
  #state = "pending";
  #value = undefined;
  #handlers = [];

  constructor(executor) {
    if (typeof executor !== "function") throw new TypeError("executor must be a function");
    let done = false;
    const resolve = (x) => { if (!done) { done = true; this.#resolveWith(x); } };
    const reject = (r) => { if (!done) { done = true; this.#settle("rejected", r); } };
    try {
      executor(resolve, reject);
    } catch (e) {
      reject(e);
    }
  }

  #resolveWith(x) {
    if (x === this) return this.#settle("rejected", new TypeError("a promise cannot resolve to itself"));
    if (x !== null && (typeof x === "object" || typeof x === "function")) {
      let then;
      try {
        then = x.then;
      } catch (e) {
        return this.#settle("rejected", e);
      }
      if (typeof then === "function") {
        let called = false;
        try {
          then.call(x, (y) => { if (!called) { called = true; this.#resolveWith(y); } },
            (r) => { if (!called) { called = true; this.#settle("rejected", r); } });
        } catch (e) {
          if (!called) { called = true; this.#settle("rejected", e); }
        }
        return;
      }
    }
    this.#settle("fulfilled", x);
  }

  #settle(state, value) {
    if (this.#state !== "pending") return;
    this.#state = state;
    this.#value = value;
    const hs = this.#handlers;
    this.#handlers = [];
    for (const h of hs) this.#schedule(h);
  }

  #schedule(h) {
    queueMicrotask(() => {
      const cb = this.#state === "fulfilled" ? h.onFulfilled : h.onRejected;
      if (typeof cb !== "function") {
        (this.#state === "fulfilled" ? h.resolve : h.reject)(this.#value);
        return;
      }
      try {
        h.resolve(cb(this.#value));
      } catch (e) {
        h.reject(e);
      }
    });
  }

  then(onFulfilled, onRejected) {
    return new MyPromise((resolve, reject) => {
      const h = { onFulfilled, onRejected, resolve, reject };
      if (this.#state === "pending") this.#handlers.push(h);
      else this.#schedule(h);
    });
  }

  catch(onRejected) {
    return this.then(undefined, onRejected);
  }

  finally(fn) {
    if (typeof fn !== "function") return this.then(fn, fn);
    return this.then(
      (v) => MyPromise.resolve(fn()).then(() => v),
      (r) => MyPromise.resolve(fn()).then(() => { throw r; }),
    );
  }

  static resolve(value) {
    if (value instanceof MyPromise) return value;
    return new MyPromise((res) => res(value));
  }

  static reject(reason) {
    return new MyPromise((_, rej) => rej(reason));
  }
}
