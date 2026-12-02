function bindFn(fn, thisArg, ...presetArgs) {
  const bound = function (...args) {
    const all = [...presetArgs, ...args];
    if (new.target) {
      return Reflect.construct(fn, all, new.target === bound ? fn : new.target);
    }
    return fn.apply(thisArg, all);
  };
  Object.defineProperty(bound, "name", { value: "bound " + fn.name, configurable: true });
  Object.defineProperty(bound, "length", { value: Math.max(0, fn.length - presetArgs.length), configurable: true });
  return bound;
}
