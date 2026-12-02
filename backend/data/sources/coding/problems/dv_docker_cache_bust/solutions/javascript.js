function firstCacheMiss(instructions, changedFiles, changedArgs, dockerignore) {
  // Recursive glob matcher (no regex): "**" any chars, "*" any chars except "/", "?" one char except "/".
  function globMatch(p, s) {
    const memo = new Map();
    const go = (i, j) => {
      const key = i * 100000 + j;
      if (memo.has(key)) return memo.get(key);
      let r;
      if (i === p.length) r = j === s.length;
      else if (p[i] === "*" && p[i + 1] === "*") {
        r = false;
        for (let k = j; k <= s.length && !r; k++) r = go(i + 2, k);
      } else if (p[i] === "*") {
        r = false;
        for (let k = j; k <= s.length && !r; k++) {
          r = go(i + 1, k);
          if (s[k] === "/") break;
        }
      } else if (p[i] === "?") r = j < s.length && s[j] !== "/" && go(i + 1, j + 1);
      else r = j < s.length && s[j] === p[i] && go(i + 1, j + 1);
      memo.set(key, r);
      return r;
    };
    return go(0, 0);
  }
  function covers(pattern, path) {
    let p = pattern.replace(/^\/+|\/+$/g, "");
    if (p.startsWith("./")) p = p.slice(2);
    if (p === "" || p === ".") return true;
    const segs = path.split("/");
    let prefix = "";
    for (let k = 0; k < segs.length; k++) {
      prefix = k === 0 ? segs[0] : prefix + "/" + segs[k];
      if (globMatch(p, prefix)) return true;
    }
    return false;
  }
  const rules = dockerignore.map((l) => l.trim()).filter((l) => l !== "" && !l.startsWith("#"))
    .map((l) => ({ neg: l.startsWith("!"), pat: l.replace(/^!+/, "") }));
  const isIgnored = (f) => {
    let res = false;
    for (const r of rules) if (covers(r.pat, f)) res = !r.neg;
    return res;
  };
  const files = changedFiles.filter((f) => !isIgnored(f));
  const changed = new Set(changedArgs);
  const live = new Set();
  const isNameChar = (c) => c !== undefined && /[A-Za-z0-9_]/.test(c);
  const references = (text, name) => {
    if (text.includes("${" + name + "}")) return true;
    let i = text.indexOf("$" + name);
    while (i >= 0) {
      if (!isNameChar(text[i + 1 + name.length])) return true;
      i = text.indexOf("$" + name, i + 1);
    }
    return false;
  };
  for (let n = 0; n < instructions.length; n++) {
    const line = instructions[n];
    const tokens = line.trim().split(/\s+/);
    const kw = tokens[0].toUpperCase();
    if (live.size > 0 && kw === "RUN") return n + 1;
    for (const a of live) if (references(line, a)) return n + 1;
    if (kw === "COPY" || kw === "ADD") {
      const plain = tokens.slice(1).filter((t) => !t.startsWith("--"));
      const sources = plain.slice(0, -1).filter((s) => !/^https?:\/\//.test(s));
      if (sources.some((s) => files.some((f) => covers(s, f)))) return n + 1;
    }
    if (kw === "ARG") {
      const name = tokens[1].split("=")[0];
      if (changed.has(name)) live.add(name);
    }
  }
  return 0;
}
