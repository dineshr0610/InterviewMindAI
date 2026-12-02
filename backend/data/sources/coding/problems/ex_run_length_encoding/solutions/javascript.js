function runLength(mode, text) {
  const out = [];
  if (mode === "encode") {
    let i = 0;
    while (i < text.length) {
      let j = i;
      while (j < text.length && text[j] === text[i]) j++;
      out.push((j - i > 1 ? String(j - i) : "") + text[i]);
      i = j;
    }
  } else {
    let n = 0, seen = false;
    for (const ch of text) {
      if (ch >= "0" && ch <= "9") { n = n * 10 + Number(ch); seen = true; }
      else { out.push(ch.repeat(seen ? n : 1)); n = 0; seen = false; }
    }
  }
  return out.join("");
}
