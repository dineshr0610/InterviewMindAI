def vlq(mode, values):
    if mode == "encode":
        out = []
        for v in values:
            groups = [v & 0x7F]
            v >>= 7
            while v:
                groups.append(v & 0x7F)
                v >>= 7
            groups.reverse()
            out.extend([g | 0x80 for g in groups[:-1]] + [groups[-1]])
        return out
    res, acc = [], 0
    for b in values:
        acc = (acc << 7) | (b & 0x7F)
        if not b & 0x80:
            res.append(acc)
            acc = 0
    return res
