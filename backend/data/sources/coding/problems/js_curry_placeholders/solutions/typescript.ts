// independent approach: holes tracked as an index queue; recursion via a closure factory
function curry(fn: (...args: any[]) => any, arity: number = fn.length): any {
  const hole = curry.placeholder;
  const build = (slots: readonly unknown[]): any =>
    function (this: unknown, ...incoming: unknown[]) {
      const merged = [...slots];
      const holes = merged.map((v, i) => (v === hole ? i : -1)).filter((i) => i >= 0);
      const queue = [...incoming];
      for (const idx of holes) {
        if (queue.length === 0) break;
        merged[idx] = queue.shift();
      }
      merged.push(...queue);
      const head = merged.slice(0, arity);
      const complete = head.length === arity && !head.includes(hole);
      return complete ? fn.apply(this, merged) : build(merged);
    };
  return build([]);
}
curry.placeholder = Symbol("curry.placeholder") as symbol;
