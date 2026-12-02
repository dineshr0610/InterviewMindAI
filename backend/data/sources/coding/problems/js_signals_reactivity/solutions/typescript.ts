interface ReadableSignal<T> { get(): T }
interface WritableSignal<T> extends ReadableSignal<T> { set(value: T): void; update(fn: (value: T) => T): void }

// independent approach: push-based "maybe stale" marking along subscriber edges plus a pull
// that confirms real changes (stopping at the first changed dependency), as a class hierarchy
abstract class RNode {
  version = 0;
  subscribers = new Set<Reactor>();
}
abstract class Reactor extends RNode {
  sources: Array<{ node: RNode; seen: number }> = [];
  maybeStale = false;
  collecting: Array<{ node: RNode; seen: number }> | null = null;
  abstract execute(): void;
  markDown(): void {
    if (this.maybeStale) return;
    this.maybeStale = true;
    for (const s of this.subscribers) s.markDown();
  }
  sourcesChanged(): boolean {
    for (const src of this.sources) {
      if (src.node instanceof ComputedNode) src.node.ensureFresh();
      if (src.node.version !== src.seen) return true;
    }
    return false;
  }
  collect(body: () => void): void {
    for (const src of this.sources) src.node.subscribers.delete(this);
    const outer = Runtime.active;
    this.collecting = [];
    Runtime.active = this;
    try {
      body();
    } finally {
      Runtime.active = outer;
      this.sources = this.collecting!;
      this.collecting = null;
      for (const src of this.sources) src.node.subscribers.add(this);
    }
  }
}
const Runtime = { active: null as Reactor | null, depth: 0, busy: false, effects: [] as EffectNode[] };

function noteRead(node: RNode): void {
  const r = Runtime.active;
  if (r === null || r.collecting === null) return;
  if (!r.collecting.some((x) => x.node === node)) r.collecting.push({ node, seen: node.version });
}

class SignalNode<T> extends RNode {
  current: T;
  constructor(current: T) { super(); this.current = current; }
  write(v: T): void {
    if (Object.is(v, this.current)) return;
    this.current = v;
    this.version += 1;
    for (const s of [...this.subscribers]) s.markDown();
    propagate();
  }
}

class ComputedNode<T> extends Reactor {
  value: T | undefined = undefined;
  ran = false;
  private readonly body: () => T;
  constructor(body: () => T) { super(); this.body = body; }
  execute(): void {
    let next!: T;
    this.collect(() => { next = this.body(); });
    if (!this.ran || !Object.is(next, this.value)) {
      this.value = next;
      this.version += 1;
    }
    this.ran = true;
  }
  ensureFresh(): void {
    if (!this.ran) {
      this.execute();
      this.maybeStale = false;
      return;
    }
    if (!this.maybeStale) return;
    this.maybeStale = false;
    if (this.sourcesChanged()) this.execute();
  }
}

class EffectNode extends Reactor {
  cleanup: (() => void) | null = null;
  dead = false;
  private readonly body: () => void | (() => void);
  constructor(body: () => void | (() => void)) { super(); this.body = body; }
  execute(): void {
    if (this.cleanup) { const c = this.cleanup; this.cleanup = null; c(); }
    this.collect(() => {
      const r = this.body();
      this.cleanup = typeof r === "function" ? r : null;
    });
  }
}

function propagate(): void {
  if (Runtime.busy || Runtime.depth > 0) return;
  Runtime.busy = true;
  try {
    let again = true;
    while (again) {
      again = false;
      for (const e of [...Runtime.effects]) {
        if (e.dead || !e.maybeStale) continue;
        e.maybeStale = false;
        if (e.sourcesChanged()) {
          e.execute();
          again = true;
        }
      }
    }
  } finally {
    Runtime.busy = false;
  }
}

function signal<T>(initial: T): WritableSignal<T> {
  const n = new SignalNode<T>(initial);
  const api: WritableSignal<T> = {
    get: () => { noteRead(n); return n.current; },
    set: (v: T) => n.write(v),
    update: (fn: (value: T) => T) => n.write(fn(n.current)),
  };
  return api;
}

function computed<T>(fn: () => T): ReadableSignal<T> {
  const n = new ComputedNode<T>(fn);
  return {
    get: () => {
      n.ensureFresh();
      noteRead(n);
      return n.value as T;
    },
  };
}

function effect(fn: () => void | (() => void)): () => void {
  const e = new EffectNode(fn);
  Runtime.effects.push(e);
  e.execute();
  return () => {
    if (e.dead) return;
    e.dead = true;
    Runtime.effects = Runtime.effects.filter((x) => x !== e);
    for (const src of e.sources) src.node.subscribers.delete(e);
    if (e.cleanup) { const c = e.cleanup; e.cleanup = null; c(); }
  };
}

function batch<T>(fn: () => T): T {
  Runtime.depth += 1;
  try {
    return fn();
  } finally {
    Runtime.depth -= 1;
    if (Runtime.depth === 0) propagate();
  }
}
