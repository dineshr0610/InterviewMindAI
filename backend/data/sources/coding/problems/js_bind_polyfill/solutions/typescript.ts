function bindFn(fn: any, thisArg: unknown, ...presetArgs: unknown[]): any {
  // independent approach: spread `new` for construction, Function.prototype.call via Reflect.apply
  function bound(this: unknown, ...args: unknown[]): unknown {
    const all = presetArgs.concat(args);
    if (new.target !== undefined) {
      return new fn(...all);
    }
    return Reflect.apply(fn, thisArg, all);
  }
  const remaining = fn.length - presetArgs.length;
  Object.defineProperties(bound, {
    name: { value: `bound ${fn.name}`, configurable: true },
    length: { value: remaining > 0 ? remaining : 0, configurable: true },
  });
  return bound;
}
