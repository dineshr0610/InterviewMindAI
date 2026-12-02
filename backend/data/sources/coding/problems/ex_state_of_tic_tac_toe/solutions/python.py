LINES = [[(r, 0), (r, 1), (r, 2)] for r in range(3)] + [[(0, c), (1, c), (2, c)] for c in range(3)] + \
        [[(0, 0), (1, 1), (2, 2)], [(0, 2), (1, 1), (2, 0)]]


def gamestate(board):
    x = sum(row.count("X") for row in board)
    o = sum(row.count("O") for row in board)
    if o > x:
        return "error: Wrong turn order: O started"
    if x - o > 1:
        return "error: Wrong turn order: X went twice"

    def wins(p):
        return any(all(board[r][c] == p for r, c in line) for line in LINES)

    xw, ow = wins("X"), wins("O")
    if (xw and ow) or (xw and x != o + 1) or (ow and x != o):
        return "error: Impossible board: game should have ended after the game was won"
    if xw or ow:
        return "win"
    if x + o == 9:
        return "draw"
    return "ongoing"
