function escapeHtml(text, context) {
  const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;" };
  const esc = (s, quotes) => s.replace(quotes ? /[&<>"']/g : /[&<>]/g, (ch) => map[ch]);
  if (context === "text") return esc(text, false);
  if (context === "attr") return esc(text, true);
  if (context === "url_attr") {
    const compact = Array.from(text).filter((ch) => ch.codePointAt(0) > 0x20).join("").toLowerCase();
    if (["javascript:", "vbscript:", "data:"].some((s) => compact.startsWith(s))) return "#";
    return esc(text, true);
  }
  return "";
}
