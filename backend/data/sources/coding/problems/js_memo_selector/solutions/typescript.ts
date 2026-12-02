type Selector<S = any, R = any> = ((state: S, ...rest: any[]) => R) & {
  recomputations(): number;
  resetRecomputations(): void;
};

// independent approach: a tiny generic "memoizeLast" built separately and reused
function memoizeLast<A extends unknown[], R>(fn: (...args: A) => R): { call(args: A): R; count: number } {
  const box = { prev: undefined as A | undefined, value: undefined as unknown as R, count: 0, call: (args: A): R => args as unknown as R };
  box.call = (args: A): R => {
    const prev = box.prev;
    let hit = prev !== undefined && prev.length === args.length;
    for (let i = 0; hit && i < args.length; i++) hit = Object.is(prev![i], args[i]) || prev![i] === args[i];
    if (!hit) {
      box.value = fn(...args);
      box.prev = args;
      box.count += 1;
    }
    return box.value;
  };
  return box;
}

function createSelector(...funcs: any[]): Selector {
  const resultFn = funcs[funcs.length - 1] as (...xs: unknown[]) => unknown;
  const rest = funcs.slice(0, -1);
  const deps: Array<(...a: unknown[]) => unknown> = rest.length === 1 && Array.isArray(rest[0]) ? rest[0] : rest;
  const memo = memoizeLast(resultFn);
  const selector = ((...args: unknown[]) => memo.call(deps.map((d) => d(...args)))) as Selector;
  selector.recomputations = () => memo.count;
  selector.resetRecomputations = () => { memo.count = 0; };
  return selector;
}
