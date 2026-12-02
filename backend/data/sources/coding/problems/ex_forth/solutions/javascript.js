function evaluate(instructions) {
  // definitions stored as closures over snapshot of the dictionary at definition time
  const builtins = {
    "+": (s) => { const b = s.pop(); s.push(s.pop() + b); },
    "-": (s) => { const b = s.pop(); s.push(s.pop() - b); },
    "*": (s) => { const b = s.pop(); s.push(s.pop() * b); },
    "/": (s) => { const b = s.pop(); const a = s.pop(); s.push(Math.trunc(a / b)); },
    "dup": (s) => { s.push(s[s.length - 1]); },
    "drop": (s) => { s.pop(); },
    "swap": (s) => { const b = s.pop(); const a = s.pop(); s.push(b, a); },
    "over": (s) => { s.push(s[s.length - 2]); },
  };
  let dict = Object.assign({}, builtins);
  const stack = [];
  const compile = (tok, d) => {
    if (/^-?\d+$/.test(tok)) { const n = Number(tok); return (s) => s.push(n); }
    const f = d[tok];
    if (!f) throw new Error("undefined operation");
    return f;
  };
  for (const line of instructions) {
    const toks = line.toLowerCase().split(" ").filter((t) => t.length);
    if (toks[0] === ":") {
      const name = toks[1];
      const fns = toks.slice(2, toks.length - 1).map((t) => compile(t, dict));
      const next = Object.assign({}, dict);
      next[name] = (s) => { for (const f of fns) f(s); };
      dict = next;
      continue;
    }
    for (const t of toks) compile(t, dict)(stack);
  }
  return stack;
}
