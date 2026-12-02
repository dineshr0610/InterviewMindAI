static int queens_rows(int n, int row, std::vector<int>& col_of) {
    if (row == n) return 1;
    int total = 0;
    for (int c = 0; c < n; c++) {
        bool ok = true;
        for (int r = 0; r < row && ok; r++) {
            int d = col_of[r] - c;
            if (d == 0 || d == row - r || d == r - row) ok = false;
        }
        if (ok) {
            col_of[row] = c;
            total += queens_rows(n, row + 1, col_of);
        }
    }
    return total;
}

int count_queen_placements(int n) {
    std::vector<int> col_of(n, 0);
    return queens_rows(n, 0, col_of);
}
