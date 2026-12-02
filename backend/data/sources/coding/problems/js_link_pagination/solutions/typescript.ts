// independent approach: a regex-driven tokenizer (link targets and quoted strings are matched as
// whole tokens) and a recursive page fetcher
function parseLinkHeader(value: string | null | undefined): Record<string, string> {
  const out: Record<string, string> = {};
  if (value === null || value === undefined || value.trim() === "") return out;
  const token = /\s*(?:<([^>]*)>|"((?:[^"\\]|\\.)*)"|([^\s<>",;=]+)|([,;=]))/y;
  type Tok = { kind: "uri" | "quoted" | "word" | "punct"; text: string };
  const toks: Tok[] = [];
  token.lastIndex = 0;
  let m: RegExpExecArray | null;
  while (token.lastIndex < value.length && (m = token.exec(value)) !== null) {
    if (m[1] !== undefined) toks.push({ kind: "uri", text: m[1] });
    else if (m[2] !== undefined) toks.push({ kind: "quoted", text: m[2].replace(/\\(.)/g, "$1") });
    else if (m[3] !== undefined) toks.push({ kind: "word", text: m[3] });
    else toks.push({ kind: "punct", text: m[4] });
  }
  let k = 0;
  while (k < toks.length) {
    if (toks[k].kind !== "uri") {
      while (k < toks.length && !(toks[k].kind === "punct" && toks[k].text === ",")) k++;
      k++;
      continue;
    }
    const target = toks[k++].text;
    const params = new Map<string, string>();
    let broken = false;
    while (k < toks.length && !(toks[k].kind === "punct" && toks[k].text === ",")) {
      if (toks[k].kind === "punct" && toks[k].text === ";") {
        k++;
        const nameTok = toks[k];
        if (!nameTok || nameTok.kind !== "word") { broken = true; continue; }
        k++;
        let v = "";
        if (toks[k] && toks[k].kind === "punct" && toks[k].text === "=") {
          k++;
          if (toks[k] && (toks[k].kind === "word" || toks[k].kind === "quoted")) v = toks[k++].text;
        }
        const nm = nameTok.text.toLowerCase();
        if (!params.has(nm)) params.set(nm, v);
      } else {
        broken = true;
        k++;
      }
    }
    k++;
    void broken;
    const rel = params.get("rel");
    if (rel === undefined || target === "") continue;
    for (const r of rel.split(/\s+/)) {
      const key = r.toLowerCase();
      if (key && out[key] === undefined) out[key] = target;
    }
  }
  return out;
}

async function fetchAllPages(
  fetchFn: (url: string) => Promise<Response>,
  url: string,
  { maxPages }: { maxPages: number },
): Promise<{ items: unknown[]; pages: number; truncated: boolean }> {
  const visited: string[] = [];
  const collected: unknown[] = [];
  const step = async (current: string): Promise<{ items: unknown[]; pages: number; truncated: boolean }> => {
    if (visited.length === maxPages) return { items: collected, pages: visited.length, truncated: true };
    if (visited.includes(current)) throw new Error(`pagination loop at ${current}`);
    visited.push(current);
    const response = await fetchFn(current);
    if (response.status < 200 || response.status > 299) throw new Error(`HTTP ${response.status} for ${current}`);
    const body = (await response.json()) as unknown[];
    for (const item of body) collected.push(item);
    const nextRef = parseLinkHeader(response.headers.get("Link")).next;
    if (nextRef === undefined) return { items: collected, pages: visited.length, truncated: false };
    return step(new URL(nextRef, current).toString());
  };
  return step(url);
}
