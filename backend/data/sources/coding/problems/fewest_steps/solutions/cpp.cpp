int fewest_steps(const std::vector<std::string>& grid) {
    int rows = (int) grid.size(), cols = (int) grid[0].size();
    if (grid[0][0] == '#' || grid[rows - 1][cols - 1] == '#') return -1;
    std::vector<std::vector<int>> dist(rows, std::vector<int>(cols, -1));
    std::queue<std::pair<int, int>> q;
    dist[0][0] = 0;
    q.push({0, 0});
    const int dr[4] = {1, -1, 0, 0}, dc[4] = {0, 0, 1, -1};
    while (!q.empty()) {
        int r = q.front().first, c = q.front().second;
        q.pop();
        if (r == rows - 1 && c == cols - 1) return dist[r][c];
        for (int d = 0; d < 4; d++) {
            int nr = r + dr[d], nc = c + dc[d];
            if (nr >= 0 && nr < rows && nc >= 0 && nc < cols && grid[nr][nc] == '.' && dist[nr][nc] < 0) {
                dist[nr][nc] = dist[r][c] + 1;
                q.push({nr, nc});
            }
        }
    }
    return -1;
}
