class Solution {
    public int[][] spiralMatrix(int size) {
        int[][] grid = new int[size][size];
        int top = 0, bottom = size - 1, left = 0, right = size - 1, k = 1;
        while (top <= bottom && left <= right) {
            for (int c = left; c <= right; c++) grid[top][c] = k++;
            top++;
            for (int r = top; r <= bottom; r++) grid[r][right] = k++;
            right--;
            if (top <= bottom) {
                for (int c = right; c >= left; c--) grid[bottom][c] = k++;
                bottom--;
            }
            if (left <= right) {
                for (int r = bottom; r >= top; r--) grid[r][left] = k++;
                left++;
            }
        }
        return grid;
    }
}
