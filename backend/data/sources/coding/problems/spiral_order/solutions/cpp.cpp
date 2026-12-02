std::vector<int> spiral_order(const std::vector<std::vector<int>>& grid) {
    int top = 0, bottom = (int) grid.size() - 1, left = 0, right = (int) grid[0].size() - 1;
    std::vector<int> out;
    while (top <= bottom && left <= right) {
        for (int c = left; c <= right; c++) out.push_back(grid[top][c]);
        for (int r = top + 1; r <= bottom; r++) out.push_back(grid[r][right]);
        if (top < bottom) for (int c = right - 1; c >= left; c--) out.push_back(grid[bottom][c]);
        if (left < right) for (int r = bottom - 1; r > top; r--) out.push_back(grid[r][left]);
        top++; bottom--; left++; right--;
    }
    return out;
}
