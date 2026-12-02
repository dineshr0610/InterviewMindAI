class Solution {
    public int[] minPath(int[][] grid, int k) {
        int n = grid.length;
        int best = n * n + 1;
        int[][] dirs = {{-1, 0}, {1, 0}, {0, -1}, {0, 1}};
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                if (grid[i][j] != 1) continue;
                for (int[] d : dirs) {
                    int r = i + d[0], c = j + d[1];
                    if (r >= 0 && r < n && c >= 0 && c < n) best = Math.min(best, grid[r][c]);
                }
            }
        }
        int[] out = new int[k];
        for (int s = 0; s < k; s++) out[s] = s % 2 == 0 ? 1 : best;
        return out;
    }
}
