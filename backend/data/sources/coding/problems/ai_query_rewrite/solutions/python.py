import re

PREFIXES = [["hey"], ["hi"], ["please"], ["can", "you", "tell", "me"], ["could", "you", "tell", "me"],
            ["i", "want", "to", "know"], ["i", "need"]]


def rewrite_query(query, abbreviations, stopwords):
    tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    original = tok(query)
    tokens = original[:]
    stripped = True
    while stripped:
        stripped = False
        for p in PREFIXES:
            if tokens[:len(p)] == p:
                tokens = tokens[len(p):]
                stripped = True
    abbr = {}
    for short, expansion in abbreviations:
        abbr.setdefault(short.lower(), tok(expansion))
    expanded = []
    for t in tokens:
        expanded.extend(abbr.get(t, [t]))
    stop = {w.lower() for w in stopwords}
    out, seen = [], set()
    for t in expanded:
        if t not in stop and t not in seen:
            seen.add(t)
            out.append(t)
    return " ".join(out if out else original)
