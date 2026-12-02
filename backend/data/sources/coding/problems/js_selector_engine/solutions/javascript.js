function querySelectorAll(root, selector) {
  // ---- index the tree
  const nodes = [];
  const walk = (n, parent, pos, siblings) => {
    const info = { n, parent, pos, siblings, index: nodes.length };
    nodes.push(info);
    const kids = n.children || [];
    const infos = [];
    info.kids = infos;
    for (let i = 0; i < kids.length; i++) infos.push(walk(kids[i], info, i, infos));
    return info;
  };
  walk(root, null, 0, null);

  // ---- parse
  const parseCompound = (src, allowNot) => {
    let i = 0;
    const tests = [];
    const ident = () => {
      const m = /^[A-Za-z_][\w-]*/.exec(src.slice(i));
      if (!m) throw new SyntaxError("expected identifier in " + src);
      i += m[0].length;
      return m[0];
    };
    while (i < src.length) {
      const ch = src[i];
      if (ch === "*") { i++; tests.push(() => true); }
      else if (ch === "#") { i++; const v = ident(); tests.push((x) => (x.n.attrs || {}).id === v); }
      else if (ch === ".") { i++; const v = ident(); tests.push((x) => ((x.n.attrs || {}).class || "").split(/\s+/).includes(v)); }
      else if (ch === "[") {
        const close = src.indexOf("]", i);
        if (close < 0) throw new SyntaxError("unclosed [");
        const body = src.slice(i + 1, close);
        i = close + 1;
        const m = /^([A-Za-z_][\w-]*)(?:([\^$*]?=)(?:"([^"]*)"|([^"\]\s]*)))?$/.exec(body);
        if (!m) throw new SyntaxError("bad attribute selector");
        const [, name, op, q, u] = m;
        const val = q !== undefined ? q : u;
        tests.push((x) => {
          const a = x.n.attrs || {};
          if (!Object.prototype.hasOwnProperty.call(a, name)) return false;
          const v = String(a[name]);
          if (!op) return true;
          if (op === "=") return v === val;
          if (val === "") return false;
          if (op === "^=") return v.startsWith(val);
          if (op === "$=") return v.endsWith(val);
          return v.includes(val);
        });
      } else if (ch === ":") {
        i++;
        const name = ident();
        if (name === "first-child") tests.push((x) => x.parent !== null && x.pos === 0);
        else if (name === "last-child") tests.push((x) => x.parent !== null && x.pos === x.siblings.length - 1);
        else if (name === "nth-child" || name === "not") {
          if (src[i] !== "(") throw new SyntaxError("expected (");
          let depth = 0, j = i;
          for (; j < src.length; j++) {
            if (src[j] === "(") depth++;
            else if (src[j] === ")") { depth--; if (depth === 0) break; }
          }
          if (j >= src.length) throw new SyntaxError("unclosed (");
          const arg = src.slice(i + 1, j).trim();
          i = j + 1;
          if (name === "nth-child") {
            if (!/^[1-9]\d*$/.test(arg)) throw new SyntaxError("bad nth-child");
            const k = Number(arg);
            tests.push((x) => x.parent !== null && x.pos === k - 1);
          } else {
            if (!allowNot) throw new SyntaxError("nested :not");
            const inner = parseCompound(arg, false);
            tests.push((x) => !inner(x));
          }
        } else throw new SyntaxError("unknown pseudo-class " + name);
      } else {
        const m = /^[A-Za-z][\w-]*/.exec(src.slice(i));
        if (!m || tests.length > 0) throw new SyntaxError("unexpected " + ch);
        i += m[0].length;
        const t = m[0].toLowerCase();
        tests.push((x) => x.n.tag.toLowerCase() === t);
      }
    }
    if (tests.length === 0) throw new SyntaxError("empty compound");
    return (x) => tests.every((t) => t(x));
  };

  const parseComplex = (src) => {
    const s = src.trim();
    if (!s) throw new SyntaxError("empty selector");
    const parts = [];
    let buf = "", i = 0, bracket = 0, paren = 0, pendingComb = null;
    const flush = () => {
      if (buf) {
        if (parts.length && pendingComb === null) pendingComb = " ";
        if (parts.length) parts.push(pendingComb);
        else if (pendingComb !== null && pendingComb !== " ") throw new SyntaxError("leading combinator");
        parts.push(parseCompound(buf, true));
        buf = "";
        pendingComb = null;
      }
    };
    for (; i < s.length; i++) {
      const ch = s[i];
      if (ch === "[") bracket++;
      if (ch === "]") bracket--;
      if (ch === "(") paren++;
      if (ch === ")") paren--;
      if (bracket === 0 && paren === 0 && (ch === ">" || ch === "+" || ch === "~")) {
        flush();
        if (pendingComb !== null && pendingComb !== " ") throw new SyntaxError("double combinator");
        if (parts.length === 0) throw new SyntaxError("leading combinator");
        pendingComb = ch;
      } else if (bracket === 0 && paren === 0 && /\s/.test(ch)) {
        flush();
        if (pendingComb === null && parts.length) pendingComb = " ";
      } else buf += ch;
    }
    flush();
    if (pendingComb !== null && pendingComb !== " ") throw new SyntaxError("trailing combinator");
    return parts;
  };

  const splitList = (s) => {
    const out = [];
    let depth = 0, cur = "";
    for (const ch of s) {
      if (ch === "(" || ch === "[") depth++;
      if (ch === ")" || ch === "]") depth--;
      if (ch === "," && depth === 0) { out.push(cur); cur = ""; } else cur += ch;
    }
    out.push(cur);
    return out;
  };

  const complexes = splitList(selector).map(parseComplex);

  const matchFrom = (parts, k, x) => {
    if (!parts[k](x)) return false;
    if (k === 0) return true;
    const comb = parts[k - 1];
    if (comb === ">") return x.parent !== null && matchFrom(parts, k - 2, x.parent);
    if (comb === " ") {
      for (let p = x.parent; p !== null; p = p.parent) if (matchFrom(parts, k - 2, p)) return true;
      return false;
    }
    if (x.parent === null) return false;
    if (comb === "+") return x.pos > 0 && matchFrom(parts, k - 2, x.siblings[x.pos - 1]);
    for (let q = x.pos - 1; q >= 0; q--) if (matchFrom(parts, k - 2, x.siblings[q])) return true;
    return false;
  };

  return nodes.filter((x) => complexes.some((parts) => matchFrom(parts, parts.length - 1, x))).map((x) => x.index);
}
