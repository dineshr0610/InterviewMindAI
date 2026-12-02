def spiral_matrix(size: int) -> list[list[int]]:
    grid = [[0] * size for _ in range(size)]
    r, c, dr, dc = 0, 0, 0, 1
    for k in range(1, size * size + 1):
        grid[r][c] = k
        nr, nc = r + dr, c + dc
        if not (0 <= nr < size and 0 <= nc < size and grid[nr][nc] == 0):
            dr, dc = dc, -dr
            nr, nc = r + dr, c + dc
        r, c = nr, nc
    return grid
