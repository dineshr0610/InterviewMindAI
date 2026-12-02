def min_path(grid, k):
    n = len(grid)
    best = n * n + 1
    for i in range(n):
        for j in range(n):
            if grid[i][j] == 1:
                for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    r, c = i + di, j + dj
                    if 0 <= r < n and 0 <= c < n:
                        best = min(best, grid[r][c])
    return [1 if step % 2 == 0 else best for step in range(k)]
