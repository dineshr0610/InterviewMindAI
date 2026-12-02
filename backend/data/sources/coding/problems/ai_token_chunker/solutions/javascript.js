function chunkText(text, chunkSize, overlap) {
  if (chunkSize < 1 || overlap < 0 || overlap >= chunkSize) return ["INVALID"];
  const tokens = text.split(/\s+/).filter((t) => t.length > 0);
  const out = [];
  if (tokens.length === 0) return out;
  const step = chunkSize - overlap;
  for (let start = 0; ; start += step) {
    out.push(tokens.slice(start, start + chunkSize).join(" "));
    if (start + chunkSize >= tokens.length) break;
  }
  return out;
}
