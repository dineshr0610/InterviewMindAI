std::vector<std::vector<int>> rotate_clockwise(const std::vector<std::vector<int>>& grid) {
    size_t rows = grid.size(), cols = grid[0].size();
    std::vector<std::vector<int>> out(cols, std::vector<int>(rows));
    for (size_t r = 0; r < rows; r++)
        for (size_t c = 0; c < cols; c++)
            out[c][rows - 1 - r] = grid[r][c];
    return out;
}
