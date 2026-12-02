// independent approach: iterative, with an explicit work stack and a Map of clones
function deepClone<T>(root: T): T {
  const clones = new Map<object, any>();
  const work: Array<() => void> = [];
  const isObj = (v: unknown): v is object => typeof v === "object" && v !== null;

  function shell(v: any): any {
    if (!isObj(v)) return v;
    const known = clones.get(v);
    if (known !== undefined) return known;
    let copy: any;
    const tag = Object.prototype.toString.call(v);
    if (tag === "[object Date]") {
      copy = new Date((v as Date).valueOf());
    } else if (tag === "[object RegExp]") {
      copy = new RegExp((v as RegExp).source, (v as RegExp).flags);
    } else if (tag === "[object Map]") {
      copy = new Map();
      work.push(() => { for (const [k, x] of v as Map<unknown, unknown>) copy.set(shell(k), shell(x)); });
    } else if (tag === "[object Set]") {
      copy = new Set();
      work.push(() => { for (const x of v as Set<unknown>) copy.add(shell(x)); });
    } else if (Array.isArray(v)) {
      copy = [];
      copy.length = v.length;
      work.push(() => { for (let i = 0; i < v.length; i++) copy[i] = shell(v[i]); });
    } else {
      copy = Object.create(Object.getPrototypeOf(v));
      work.push(() => { for (const key of Object.keys(v)) copy[key] = shell((v as any)[key]); });
    }
    clones.set(v, copy);
    return copy;
  }

  const result = shell(root);
  while (work.length > 0) {
    const job = work.pop()!;
    job();
  }
  return result;
}
