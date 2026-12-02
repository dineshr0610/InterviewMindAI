function selectorSpecificity(selectors: string[]): number[][] {
  const legacy = ["before", "after", "first-line", "first-letter"];
  const tokenRe = /#[\w-]*|\.[\w-]*|\[[^\]]*\]|::[\w-]*|:[\w-]*(\([^)]*\))?|[\w-]+\|?|./g;
  const result: number[][] = [];
  for (const sel of selectors) {
    const spec = [0, 0, 0];
    const tokens = sel.match(tokenRe) || [];
    for (const tok of tokens) {
      if (tok[0] === "#") spec[0]++;
      else if (tok[0] === "." || tok[0] === "[") spec[1]++;
      else if (tok.startsWith("::")) spec[2]++;
      else if (tok[0] === ":") {
        const name = tok.slice(1).replace(/\(.*$/, "").toLowerCase();
        if (legacy.indexOf(name) !== -1) spec[2]++;
        else spec[1]++;
      } else if (/^[\w-]+$/.test(tok)) spec[2]++;   // 'ns|' (namespace prefix) adds nothing
    }
    result.push(spec);
  }
  return result;
}
