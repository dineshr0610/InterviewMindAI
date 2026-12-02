def bpe_encode(text, merges, vocab):
    rank = {}
    for i, m in enumerate(merges):
        a, b = m.split(" ")
        rank.setdefault((a, b), i)
    ids = {s: i for i, s in enumerate(vocab)}
    unk = ids["<unk>"]
    out = []
    for word in text.split():
        syms = list(word) + ["</w>"]
        while len(syms) > 1:
            best = None
            for i in range(len(syms) - 1):
                r = rank.get((syms[i], syms[i + 1]))
                if r is not None and (best is None or r < best):
                    best = r
            if best is None:
                break
            a, b = merges[best].split(" ")
            merged, i = [], 0
            while i < len(syms):
                if i + 1 < len(syms) and syms[i] == a and syms[i + 1] == b:
                    merged.append(a + b)
                    i += 2
                else:
                    merged.append(syms[i])
                    i += 1
            syms = merged
        out.append([ids.get(s, unk) for s in syms])
    return out
