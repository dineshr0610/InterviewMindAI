// independent approach: keep the existing prototype object and re-parent it with setPrototypeOf;
// isInstance uses Object.prototype.isPrototypeOf semantics written as a recursive walk
function inherit(Child: any, Parent: any): any {
  const existing = Child.prototype;
  Object.setPrototypeOf(existing, Parent.prototype);
  if (!Object.prototype.hasOwnProperty.call(existing, "constructor") || existing.constructor !== Child) {
    Object.defineProperty(existing, "constructor", { value: Child, writable: true, configurable: true, enumerable: false });
  }
  Object.setPrototypeOf(Child, Parent);
  return Child;
}

function chainHas(obj: object | null, target: object): boolean {
  if (obj === null) return false;
  return obj === target || chainHas(Object.getPrototypeOf(obj), target);
}

function isInstance(value: unknown, Ctor: unknown): boolean {
  if (typeof Ctor !== "function") throw new TypeError("not callable");
  const proto: unknown = (Ctor as { prototype?: unknown }).prototype;
  const isObj = (x: unknown): x is object => (typeof x === "object" && x !== null) || typeof x === "function";
  if (!isObj(value)) return false;
  if (!isObj(proto)) throw new TypeError("bad prototype");
  return chainHas(Object.getPrototypeOf(value), proto);
}
