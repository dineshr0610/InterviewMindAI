function selectorSpecificity(selectors) {
  const isName = (ch) => /[A-Za-z0-9_-]/.test(ch);
  const legacy = new Set(["before", "after", "first-line", "first-letter"]);
  return selectors.map((sel) => {
    let a = 0, b = 0, c = 0, i = 0;
    const n = sel.length;
    const nameEnd = (j) => { while (j < n && isName(sel[j])) j++; return j; };
    while (i < n) {
      const ch = sel[i];
      if (ch === "#") { a++; i = nameEnd(i + 1); }
      else if (ch === ".") { b++; i = nameEnd(i + 1); }
      else if (ch === "[") { b++; i = sel.indexOf("]", i) + 1; }
      else if (ch === ":") {
        if (sel[i + 1] === ":") { c++; i = nameEnd(i + 2); }
        else {
          const j = nameEnd(i + 1);
          if (legacy.has(sel.slice(i + 1, j).toLowerCase())) c++; else b++;
          i = j;
        }
        if (sel[i] === "(") i = sel.indexOf(")", i) + 1;
      }
      else if (isName(ch)) {
        const j = nameEnd(i);
        if (sel[j] !== "|") c++;   // 'ns|' is a namespace prefix, not a type selector
        i = j;
      }
      else i++;
    }
    return [a, b, c];
  });
}
