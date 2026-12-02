def combinations(total, size, exclude):
    banned = set(exclude)
    out = []

    def go(start, left, need, cur):
        if need == 0:
            if left == 0:
                out.append(list(cur))
            return
        for d in range(start, 10):
            if d > left:
                break
            if d in banned:
                continue
            cur.append(d)
            go(d + 1, left - d, need - 1, cur)
            cur.pop()

    go(1, total, size, [])
    return out
