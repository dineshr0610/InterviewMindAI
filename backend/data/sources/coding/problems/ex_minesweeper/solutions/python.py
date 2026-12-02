def annotate(minefield: list[str]) -> list[str]:
    rows = len(minefield)
    out = []
    for r in range(rows):
        line = []
        for c in range(len(minefield[r])):
            if minefield[r][c] == "*":
                line.append("*")
                continue
            count = 0
            for nr in range(max(0, r - 1), min(rows, r + 2)):
                for nc in range(max(0, c - 1), min(len(minefield[nr]), c + 2)):
                    if minefield[nr][nc] == "*":
                        count += 1
            line.append(str(count) if count else " ")
        out.append("".join(line))
    return out
