function inherit(Child, Parent) {
  const proto = Object.create(Parent.prototype, Object.getOwnPropertyDescriptors(Child.prototype));
  Object.defineProperty(proto, "constructor", { value: Child, writable: true, configurable: true, enumerable: false });
  Child.prototype = proto;
  Object.setPrototypeOf(Child, Parent);
  return Child;
}

function isInstance(value, Ctor) {
  if (typeof Ctor !== "function") throw new TypeError("not callable");
  if (value === null || (typeof value !== "object" && typeof value !== "function")) return false;
  const target = Ctor.prototype;
  if (target === null || (typeof target !== "object" && typeof target !== "function")) throw new TypeError("bad prototype");
  let p = Object.getPrototypeOf(value);
  while (p !== null) {
    if (p === target) return true;
    p = Object.getPrototypeOf(p);
  }
  return false;
}
