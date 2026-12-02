function groundingCheck(answer, chunks) {
  const norm = (s) => s.toLowerCase().replace(/[ \t\n\r]+/g, " ").trim();
  const normed = chunks.map(norm);
  const pos = [];
  for (let i = 0; i < answer.length; i++) if (answer[i] === '"') pos.push(i);
  const ws = (c) => c === " " || c === "\t" || c === "\n" || c === "\r";
  const isDigit = (c) => c >= "0" && c <= "9";
  const issues = [];
  for (let q = 0; q + 1 < pos.length; q += 2) {
    const label = "q" + (q / 2 + 1);
    const span = norm(answer.slice(pos[q] + 1, pos[q + 1]));
    const markers = [];
    let j = pos[q + 1] + 1;
    for (;;) {
      let k = j;
      while (k < answer.length && ws(answer[k])) k++;
      if (answer[k] !== "[") break;
      let e = k + 1;
      while (e < answer.length && isDigit(answer[e])) e++;
      const len = e - k - 1;
      if (len < 1 || len > 6 || answer[e] !== "]") break;
      markers.push(parseInt(answer.slice(k + 1, e), 10));
      j = e + 1;
    }
    if (span === "") { issues.push(label + " EMPTY"); continue; }
    if (markers.length === 0) { issues.push(label + " UNCITED"); continue; }
    let ok = false;
    for (const n of markers) {
      if (n >= 1 && n <= chunks.length) { if (normed[n - 1].includes(span)) ok = true; }
      else issues.push(label + " INVALID " + n);
    }
    if (!ok) issues.push(label + " UNGROUNDED");
  }
  return issues;
}
