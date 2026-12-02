function curry(fn, arity = fn.length) {
  const P = curry.placeholder;
  function make(collected) {
    return function curried(...args) {
      const next = collected.slice();
      let j = 0;
      for (let i = 0; i < next.length && j < args.length; i++) {
        if (next[i] === P) next[i] = args[j++];
      }
      while (j < args.length) next.push(args[j++]);
      let ready = next.length >= arity;
      for (let i = 0; ready && i < arity; i++) if (next[i] === P) ready = false;
      if (ready) return fn.apply(this, next);
      return make(next);
    };
  }
  return make([]);
}
curry.placeholder = Symbol("curry.placeholder");
