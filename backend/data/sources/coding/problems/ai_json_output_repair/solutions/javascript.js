function repairJsonOutput(raw, required, types) {
  let text = raw;
  const fence = text.indexOf("```");
  if (fence !== -1) {
    const nl = text.indexOf("\n", fence);
    text = nl === -1 ? "" : text.slice(nl + 1);
    const end = text.indexOf("```");
    if (end !== -1) text = text.slice(0, end);
  }
  const start = text.indexOf("{");
  const stop = text.lastIndexOf("}");
  if (start === -1 || stop < start) return { error: "no_object" };
  text = text.slice(start, stop + 1);
  let out = "";
  let inStr = false, esc = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inStr) {
      out += ch;
      if (esc) esc = false;
      else if (ch === "\\") esc = true;
      else if (ch === '"') inStr = false;
      continue;
    }
    if (ch === '"') inStr = true;
    else if (ch === ",") {
      let j = i + 1;
      while (j < text.length && " \t\r\n".includes(text[j])) j++;
      if (j < text.length && (text[j] === "}" || text[j] === "]")) continue;
    }
    out += ch;
  }
  let obj;
  try { obj = JSON.parse(out); } catch (e) { return { error: "parse_error" }; }
  if (obj === null || typeof obj !== "object" || Array.isArray(obj)) return { error: "parse_error" };
  const ok = (v, t) => {
    switch (t) {
      case "string": return typeof v === "string";
      case "boolean": return typeof v === "boolean";
      case "null": return v === null;
      case "array": return Array.isArray(v);
      case "object": return v !== null && typeof v === "object" && !Array.isArray(v);
      case "number": return typeof v === "number";
      default: return typeof v === "number" && Number.isInteger(v);
    }
  };
  const result = {};
  for (let k = 0; k < required.length; k++) {
    const key = required[k];
    if (!Object.prototype.hasOwnProperty.call(obj, key)) return { error: "missing:" + key };
    if (!ok(obj[key], types[k])) return { error: "type:" + key };
    result[key] = obj[key];
  }
  return result;
}
