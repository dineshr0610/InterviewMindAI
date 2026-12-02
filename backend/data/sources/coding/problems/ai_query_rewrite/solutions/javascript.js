function rewriteQuery(query, abbreviations, stopwords) {
  const tok = (s) => s.toLowerCase().match(/[a-z0-9]+/g) || [];
  const prefixes = [["hey"], ["hi"], ["please"], ["can", "you", "tell", "me"], ["could", "you", "tell", "me"],
    ["i", "want", "to", "know"], ["i", "need"]];
  const original = tok(query);
  let tokens = original.slice();
  let again = true;
  while (again) {
    again = false;
    for (const p of prefixes) {
      if (tokens.length >= p.length && p.every((w, i) => tokens[i] === w)) { tokens = tokens.slice(p.length); again = true; }
    }
  }
  const abbr = new Map();
  for (const [s, e] of abbreviations) if (!abbr.has(s.toLowerCase())) abbr.set(s.toLowerCase(), tok(e));
  const stop = new Set(stopwords.map((w) => w.toLowerCase()));
  const seen = new Set(), out = [];
  for (const t of tokens) {
    for (const x of (abbr.has(t) ? abbr.get(t) : [t])) {
      if (!stop.has(x) && !seen.has(x)) { seen.add(x); out.push(x); }
    }
  }
  return (out.length ? out : original).join(" ");
}
