function sortVersions(versions) {
  const IDENT = /^[0-9A-Za-z-]+$/;
  const NUMBER = /^(0|[1-9][0-9]*)$/;
  const DIGITS = /^[0-9]+$/;
  const cmpNum = (a, b) => (a.length !== b.length ? (a.length < b.length ? -1 : 1) : a < b ? -1 : a > b ? 1 : 0);
  const parse = (v) => {
    let s = v.startsWith("v") ? v.slice(1) : v;
    const plus = s.indexOf("+");
    if (plus >= 0) {
      if (!s.slice(plus + 1).split(".").every((x) => IDENT.test(x))) return null;
      s = s.slice(0, plus);
    }
    let pre = [];
    const dash = s.indexOf("-");
    if (dash >= 0) {
      pre = s.slice(dash + 1).split(".");
      if (!pre.every((x) => IDENT.test(x) && (!DIGITS.test(x) || NUMBER.test(x)))) return null;
      s = s.slice(0, dash);
    }
    const core = s.split(".");
    if (core.length !== 3 || !core.every((x) => NUMBER.test(x))) return null;
    return { core, pre, v };
  };
  const compare = (x, y) => {
    for (let i = 0; i < 3; i++) {
      const c = cmpNum(x.core[i], y.core[i]);
      if (c) return c;
    }
    if (!x.pre.length || !y.pre.length) return (x.pre.length ? 0 : 1) - (y.pre.length ? 0 : 1);
    for (let i = 0; i < Math.min(x.pre.length, y.pre.length); i++) {
      const a = x.pre[i], b = y.pre[i];
      const an = DIGITS.test(a), bn = DIGITS.test(b);
      const c = an && bn ? cmpNum(a, b) : an ? -1 : bn ? 1 : a < b ? -1 : a > b ? 1 : 0;
      if (c) return c;
    }
    return x.pre.length - y.pre.length;
  };
  return versions.map(parse).filter((p) => p !== null).sort(compare).map((p) => p.v);
}
