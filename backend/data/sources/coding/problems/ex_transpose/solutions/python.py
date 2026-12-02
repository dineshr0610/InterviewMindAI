def transpose(lines: list[str]) -> list[str]:
    padded = []
    width = 0
    for line in reversed(lines):
        width = max(width, len(line))
        padded.append(line.ljust(width))
    padded.reverse()
    return ["".join(row[c] for row in padded if c < len(row)) for c in range(width)]
