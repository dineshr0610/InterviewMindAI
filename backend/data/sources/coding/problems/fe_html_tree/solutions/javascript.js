function parseHtml(html) {
  const VOID = new Set(["br", "hr", "img", "input", "meta", "link"]);
  const isWs = (c) => c === " " || c === "\t" || c === "\r" || c === "\n";
  const root = { tag: null, children: [] };
  const stack = [root];
  const n = html.length;
  let i = 0;
  while (i < n) {
    if (html.startsWith("<!--", i)) {
      const end = html.indexOf("-->", i + 4);
      i = end === -1 ? n : end + 3;
    } else if (html.startsWith("</", i)) {
      const end = html.indexOf(">", i);
      const name = html.slice(i + 2, end).trim().toLowerCase();
      i = end + 1;
      for (let d = stack.length - 1; d > 0; d--) {
        if (stack[d].tag === name) { stack.length = d; break; }
      }
    } else if (html[i] === "<") {
      let j = i + 1;
      while (j < n && /[A-Za-z0-9]/.test(html[j])) j++;
      const tag = html.slice(i + 1, j).toLowerCase();
      const attrs = {};
      let selfClosing = false;
      for (;;) {
        while (isWs(html[j])) j++;
        if (html[j] === ">") { j++; break; }
        if (html.startsWith("/>", j)) { selfClosing = true; j += 2; break; }
        let k = j;
        while (/[A-Za-z0-9_:-]/.test(html[k])) k++;
        const name = html.slice(j, k).toLowerCase();
        j = k;
        while (isWs(html[j])) j++;
        let value = "";
        if (html[j] === "=") {
          j++;
          while (isWs(html[j])) j++;
          const quote = html[j];
          const close = html.indexOf(quote, j + 1);
          value = html.slice(j + 1, close);
          j = close + 1;
        }
        if (!Object.prototype.hasOwnProperty.call(attrs, name)) attrs[name] = value;
      }
      const node = { tag, attrs, children: [] };
      stack[stack.length - 1].children.push(node);
      if (!selfClosing && !VOID.has(tag)) stack.push(node);
      i = j;
    } else {
      let j = html.indexOf("<", i);
      if (j === -1) j = n;
      const text = html.slice(i, j).replace(/^[ \t\r\n]+|[ \t\r\n]+$/g, "");
      if (text) stack[stack.length - 1].children.push(text);
      i = j;
    }
  }
  return root.children;
}
