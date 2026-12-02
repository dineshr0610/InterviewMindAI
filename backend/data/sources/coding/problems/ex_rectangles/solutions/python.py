def rectangles(strings):
    corners = [(r, c) for r, line in enumerate(strings) for c, ch in enumerate(line) if ch == "+"]
    cs = set(corners)

    def hline(r, c1, c2):
        return all(strings[r][c] in "-+" for c in range(c1, c2 + 1))

    def vline(c, r1, r2):
        return all(strings[r][c] in "|+" for r in range(r1, r2 + 1))

    count = 0
    for (r1, c1) in corners:
        for (r2, c2) in corners:
            if r2 > r1 and c2 > c1 and (r1, c2) in cs and (r2, c1) in cs:
                if hline(r1, c1, c2) and hline(r2, c1, c2) and vline(c1, r1, r2) and vline(c2, r1, r2):
                    count += 1
    return count
