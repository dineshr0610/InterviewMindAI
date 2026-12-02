def winner(board):
    grid = [row.replace(" ", "") for row in board]
    rows, cols = len(grid), len(grid[0]) if grid else 0

    def connected(player, starts, is_goal):
        stack = [s for s in starts if grid[s[0]][s[1]] == player]
        seen = set(stack)
        while stack:
            r, c = stack.pop()
            if is_goal(r, c):
                return True
            for dr, dc in ((0, -1), (0, 1), (-1, 0), (-1, 1), (1, -1), (1, 0)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in seen and grid[nr][nc] == player:
                    seen.add((nr, nc))
                    stack.append((nr, nc))
        return False

    if connected("O", [(0, c) for c in range(cols)], lambda r, c: r == rows - 1):
        return "O"
    if connected("X", [(r, 0) for r in range(rows)], lambda r, c: c == cols - 1):
        return "X"
    return ""
