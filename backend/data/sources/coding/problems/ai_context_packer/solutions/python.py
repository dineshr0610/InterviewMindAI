def pack_context(sources, texts, scores, budget):
    order = sorted(range(len(texts)), key=lambda i: (-scores[i], i))
    seen, number, chunk_lines = set(), {}, []
    left = budget
    for i in order:
        toks = texts[i].split()
        if not toks:
            continue
        key = " ".join(t.lower() for t in toks)
        if key in seen:
            continue
        new_source = sources[i] not in number
        cost = len(toks) + 2 + (3 if new_source else 0)
        if cost > left:
            continue
        left -= cost
        seen.add(key)
        if new_source:
            number[sources[i]] = len(number) + 1
        chunk_lines.append("[%d] %s" % (number[sources[i]], " ".join(toks)))
    src_lines = ["Source [%d]: %s" % (n, s) for s, n in sorted(number.items(), key=lambda kv: kv[1])]
    return chunk_lines + src_lines
