import java.util.*;

class Solution {
    public int fewestSteps(String[] grid) {
        int rows = grid.length, cols = grid[0].length();
        if (grid[0].charAt(0) == '#' || grid[rows - 1].charAt(cols - 1) == '#') return -1;
        int[][] dist = new int[rows][cols];
        for (int[] row : dist) Arrays.fill(row, -1);
        dist[0][0] = 0;
        ArrayDeque<int[]> queue = new ArrayDeque<>();
        queue.add(new int[]{0, 0});
        int[][] moves = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!queue.isEmpty()) {
            int[] cell = queue.poll();
            if (cell[0] == rows - 1 && cell[1] == cols - 1) return dist[cell[0]][cell[1]];
            for (int[] m : moves) {
                int r = cell[0] + m[0], c = cell[1] + m[1];
                if (r >= 0 && r < rows && c >= 0 && c < cols && grid[r].charAt(c) == '.' && dist[r][c] < 0) {
                    dist[r][c] = dist[cell[0]][cell[1]] + 1;
                    queue.add(new int[]{r, c});
                }
            }
        }
        return -1;
    }
}
