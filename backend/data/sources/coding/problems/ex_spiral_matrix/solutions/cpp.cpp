std::vector<std::vector<int>> spiral_matrix(int size) {
    std::vector<std::vector<int>> grid(size, std::vector<int>(size, 0));
    int r = 0, c = 0, dr = 0, dc = 1;
    for (int k = 1; k <= size * size; k++) {
        grid[r][c] = k;
        int nr = r + dr, nc = c + dc;
        if (nr < 0 || nr >= size || nc < 0 || nc >= size || grid[nr][nc] != 0) {
            int t = dr;
            dr = dc;
            dc = -t;
            nr = r + dr;
            nc = c + dc;
        }
        r = nr;
        c = nc;
    }
    return grid;
}
