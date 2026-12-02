DIRS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]


def search(grid, words):
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    out = []
    for w in words:
        found = []
        for r in range(rows):
            for c in range(cols):
                if found or grid[r][c] != w[0]:
                    continue
                for dr, dc in DIRS:
                    er, ec = r + dr * (len(w) - 1), c + dc * (len(w) - 1)
                    if not (0 <= er < rows and 0 <= ec < cols):
                        continue
                    if all(grid[r + dr * k][c + dc * k] == w[k] for k in range(len(w))):
                        found = [c + 1, r + 1, ec + 1, er + 1]
                        break
        out.append(found)
    return out
