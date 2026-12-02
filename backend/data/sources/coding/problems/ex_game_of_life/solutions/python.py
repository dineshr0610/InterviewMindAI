def tick(matrix):
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    out = []
    for r in range(rows):
        row = []
        for c in range(cols):
            n = sum(matrix[rr][cc] for rr in range(max(0, r - 1), min(rows, r + 2))
                    for cc in range(max(0, c - 1), min(cols, c + 2)) if (rr, cc) != (r, c))
            alive = matrix[r][c] == 1
            row.append(1 if (alive and n in (2, 3)) or (not alive and n == 3) else 0)
        out.append(row)
    return out
