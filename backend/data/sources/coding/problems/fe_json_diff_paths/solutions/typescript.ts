function jsonDiffPaths(left: any, right: any): string[] {
  const kind = (v: any): string => (v === null ? "null" : Array.isArray(v) ? "array" : typeof v);
  const out: string[] = [];
  const stack: Array<[any, any, string]> = [[left, right, "$"]];
  while (stack.length > 0) {
    const [a, b, path] = stack.pop() as [any, any, string];
    const ka = kind(a);
    if (ka !== kind(b)) {
      out.push(path);
    } else if (ka === "object") {
      const keys = new Set<string>(Object.keys(a).concat(Object.keys(b)));
      keys.forEach((k) => {
        const inA = Object.prototype.hasOwnProperty.call(a, k);
        const inB = Object.prototype.hasOwnProperty.call(b, k);
        if (inA && inB) stack.push([a[k], b[k], `${path}.${k}`]);
        else out.push(`${path}.${k}`);
      });
    } else if (ka === "array") {
      const n = Math.max(a.length, b.length);
      for (let i = 0; i < n; i++) {
        if (i < a.length && i < b.length) stack.push([a[i], b[i], `${path}[${i}]`]);
        else out.push(`${path}[${i}]`);
      }
    } else if (a !== b) {
      out.push(path);
    }
  }
  out.sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
  return out;
}
