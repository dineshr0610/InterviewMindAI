type Executor<T> = (resolve: (value: T | PromiseLike<T>) => void, reject: (reason?: unknown) => void) => void;
type Reaction = { kind: "ok" | "fail"; run: (value: unknown) => void };

// independent approach: reactions stored as two closures per then(), a standalone
// resolution function, and an explicit microtask queue drained by one queueMicrotask call
const reactionQueue: Array<() => void> = [];
let draining = false;
function enqueueJob(job: () => void): void {
  reactionQueue.push(job);
  if (!draining) {
    draining = true;
    queueMicrotask(() => {
      while (reactionQueue.length > 0) {
        const next = reactionQueue.shift()!;
        next();
      }
      draining = false;
    });
  }
}

function adopt(target: MyPromise<any>, x: unknown, fulfil: (v: unknown) => void, fail: (r: unknown) => void): void {
  if (x === target) {
    fail(new TypeError("chaining cycle detected"));
    return;
  }
  const objectLike = (typeof x === "object" && x !== null) || typeof x === "function";
  if (!objectLike) {
    fulfil(x);
    return;
  }
  let thenFn: unknown;
  try {
    thenFn = (x as { then?: unknown }).then;
  } catch (err) {
    fail(err);
    return;
  }
  if (typeof thenFn !== "function") {
    fulfil(x);
    return;
  }
  let once = false;
  const ok = (y: unknown) => {
    if (once) return;
    once = true;
    adopt(target, y, fulfil, fail);
  };
  const no = (r: unknown) => {
    if (once) return;
    once = true;
    fail(r);
  };
  try {
    thenFn.call(x, ok, no);
  } catch (err) {
    no(err);
  }
}

class MyPromise<T> {
  private status: "pending" | "ok" | "fail" = "pending";
  private result: unknown = undefined;
  private reactions: Reaction[] = [];

  constructor(executor: Executor<T>) {
    if (typeof executor !== "function") throw new TypeError("MyPromise needs an executor function");
    let locked = false;
    const fulfil = (v: unknown) => this.finish("ok", v);
    const fail = (r: unknown) => this.finish("fail", r);
    try {
      executor(
        (value) => { if (!locked) { locked = true; adopt(this, value, fulfil, fail); } },
        (reason) => { if (!locked) { locked = true; fail(reason); } },
      );
    } catch (err) {
      if (!locked) {
        locked = true;
        fail(err);
      }
    }
  }

  private finish(status: "ok" | "fail", value: unknown): void {
    if (this.status !== "pending") return;
    this.status = status;
    this.result = value;
    const list = this.reactions;
    this.reactions = [];
    list.forEach((r) => this.fire(r));
  }

  private fire(r: Reaction): void {
    if (r.kind === this.status) {
      const v = this.result;
      enqueueJob(() => r.run(v));
    }
  }

  then<A = T, B = never>(
    onFulfilled?: ((value: T) => A | PromiseLike<A>) | null,
    onRejected?: ((reason: unknown) => B | PromiseLike<B>) | null,
  ): MyPromise<A | B> {
    let next!: MyPromise<A | B>;
    let nextFulfil!: (v: unknown) => void;
    let nextFail!: (r: unknown) => void;
    next = new MyPromise<A | B>((res, rej) => {
      nextFulfil = (v) => res(v as A | B);
      nextFail = rej;
    });
    const wrap = (handler: ((v: any) => unknown) | null | undefined, passthrough: (v: unknown) => void) => (v: unknown) => {
      if (typeof handler !== "function") {
        passthrough(v);
        return;
      }
      let out: unknown;
      try {
        out = handler(v);
      } catch (err) {
        nextFail(err);
        return;
      }
      if (out === next) {
        nextFail(new TypeError("chaining cycle detected"));
        return;
      }
      nextFulfil(out);
    };
    const pair: Reaction[] = [
      { kind: "ok", run: wrap(onFulfilled, nextFulfil) },
      { kind: "fail", run: wrap(onRejected, nextFail) },
    ];
    if (this.status === "pending") this.reactions.push(...pair);
    else pair.forEach((r) => this.fire(r));
    return next;
  }

  catch<B = never>(onRejected?: ((reason: unknown) => B | PromiseLike<B>) | null): MyPromise<T | B> {
    return this.then(undefined, onRejected) as MyPromise<T | B>;
  }

  finally(fn?: (() => unknown) | null): MyPromise<T> {
    if (typeof fn !== "function") return this.then(fn as any, fn as any) as MyPromise<T>;
    return this.then(
      (value) => new MyPromise<T>((res, rej) => {
        let side: unknown;
        try { side = fn(); } catch (e) { rej(e); return; }
        MyPromise.resolve(side).then(() => res(value), rej);
      }),
      (reason) => new MyPromise<T>((_, rej) => {
        let side: unknown;
        try { side = fn(); } catch (e) { rej(e); return; }
        MyPromise.resolve(side).then(() => rej(reason), rej);
      }),
    ) as MyPromise<T>;
  }

  static resolve<U>(value: U | PromiseLike<U>): MyPromise<U> {
    return value instanceof MyPromise ? (value as MyPromise<U>) : new MyPromise<U>((res) => res(value));
  }

  static reject<U = never>(reason?: unknown): MyPromise<U> {
    return new MyPromise<U>((_, rej) => rej(reason));
  }
}
