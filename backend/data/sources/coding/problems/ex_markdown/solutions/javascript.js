function parse(markdown) {
  const inline = (s) => {
    // manual scanner: bold markers first, then italic markers
    const wrap = (text, marker, tag) => {
      let res = "", i = 0;
      while (i < text.length) {
        const a = text.indexOf(marker, i);
        if (a < 0) break;
        const b = text.indexOf(marker, a + marker.length + 1);
        if (b < 0) break;
        res += text.slice(i, a) + "<" + tag + ">" + text.slice(a + marker.length, b) + "</" + tag + ">";
        i = b + marker.length;
      }
      return res + text.slice(i);
    };
    return wrap(wrap(s, "__", "strong"), "_", "em");
  };
  const blocks = [];
  for (const line of markdown.split("\n")) {
    let h = 0;
    while (line[h] === "#") h++;
    if (h >= 1 && h <= 6 && line[h] === " ") blocks.push({ t: "h", html: `<h${h}>${inline(line.slice(h + 1))}</h${h}>` });
    else if (line.startsWith("* ")) blocks.push({ t: "li", html: `<li>${inline(line.slice(2))}</li>` });
    else blocks.push({ t: "p", html: `<p>${inline(line)}</p>` });
  }
  let out = "";
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i];
    if (b.t === "li" && (i === 0 || blocks[i - 1].t !== "li")) out += "<ul>";
    out += b.html;
    if (b.t === "li" && (i === blocks.length - 1 || blocks[i + 1].t !== "li")) out += "</ul>";
  }
  return out;
}
