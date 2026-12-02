function answer(question) {
  const m = /^What is(.*)\?$/.exec(question);
  if (!m) return "error: unknown operation";
  const text = m[1].replace(/multiplied by/g, "*").replace(/divided by/g, "/")
    .replace(/\bplus\b/g, "+").replace(/\bminus\b/g, "_");
  const toks = text.trim() === "" ? [] : text.trim().split(/\s+/);
  const isNum = (t) => /^-?\d+$/.test(t);
  const isOp = (t) => t === "+" || t === "_" || t === "*" || t === "/";
  for (const t of toks) if (!isNum(t) && !isOp(t)) return "error: unknown operation";
  // grammar: num (op num)*
  if (toks.length % 2 === 0) return "error: syntax error";
  for (let i = 0; i < toks.length; i++) {
    if (i % 2 === 0 && !isNum(toks[i])) return "error: syntax error";
    if (i % 2 === 1 && !isOp(toks[i])) return "error: syntax error";
  }
  let acc = Number(toks[0]);
  for (let i = 1; i < toks.length; i += 2) {
    const b = Number(toks[i + 1]);
    switch (toks[i]) {
      case "+": acc += b; break;
      case "_": acc -= b; break;
      case "*": acc *= b; break;
      case "/": acc = Math.trunc(acc / b); break;
    }
  }
  return String(acc);
}
