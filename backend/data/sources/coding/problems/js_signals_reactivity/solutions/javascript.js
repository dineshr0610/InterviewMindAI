let __observer = null;
let __batchDepth = 0;
let __flushing = false;
const __effects = [];

function __track(node) {
  if (!__observer) return;
  if (__observer.newDeps.some((d) => d.node === node)) return;
  __observer.newDeps.push({ node, version: node.version });
}

function __refresh(c) {
  if (!c.computed) return;
  if (c.deps === null) return __recompute(c);
  for (const d of c.deps) {
    __refresh(d.node);
    if (d.node.version !== d.version) return __recompute(c);
  }
}

function __recompute(c) {
  const prev = __observer;
  c.newDeps = [];
  __observer = c;
  let v;
  try {
    v = c.fn();
  } finally {
    __observer = prev;
  }
  c.deps = c.newDeps;
  if (!c.hasValue || !Object.is(v, c.value)) {
    c.value = v;
    c.hasValue = true;
    c.version++;
  }
}

function __stale(e) {
  for (const d of e.deps) {
    __refresh(d.node);
    if (d.node.version !== d.version) return true;
  }
  return false;
}

function __run(e) {
  if (typeof e.cleanup === "function") { const c = e.cleanup; e.cleanup = null; c(); }
  const prev = __observer;
  e.newDeps = [];
  __observer = e;
  try {
    const r = e.fn();
    e.cleanup = typeof r === "function" ? r : null;
  } finally {
    __observer = prev;
    e.deps = e.newDeps;
  }
}

function __flush() {
  if (__flushing || __batchDepth > 0) return;
  __flushing = true;
  try {
    let ran = true;
    while (ran) {
      ran = false;
      for (const e of __effects.slice()) {
        if (!e.disposed && __stale(e)) { __run(e); ran = true; }
      }
    }
  } finally {
    __flushing = false;
  }
}

function signal(initial) {
  const node = {
    computed: false, version: 0, value: initial,
    get() { __track(node); return node.value; },
    set(v) {
      if (Object.is(v, node.value)) return;
      node.value = v;
      node.version++;
      __flush();
    },
    update(fn) { node.set(fn(node.value)); },
  };
  return node;
}

function computed(fn) {
  const node = {
    computed: true, version: 0, value: undefined, hasValue: false, deps: null, fn,
    get() { __refresh(node); __track(node); return node.value; },
  };
  return node;
}

function effect(fn) {
  const e = { fn, deps: [], cleanup: null, disposed: false };
  __effects.push(e);
  __run(e);
  return () => {
    if (e.disposed) return;
    e.disposed = true;
    const i = __effects.indexOf(e);
    if (i >= 0) __effects.splice(i, 1);
    if (typeof e.cleanup === "function") { const c = e.cleanup; e.cleanup = null; c(); }
  };
}

function batch(fn) {
  __batchDepth++;
  try {
    return fn();
  } finally {
    __batchDepth--;
    if (__batchDepth === 0) __flush();
  }
}
