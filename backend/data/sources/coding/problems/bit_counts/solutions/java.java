class Solution {
    public int[] bitCounts(int n) {
        int[] counts = new int[n + 1];
        for (int i = 1; i <= n; i++) counts[i] = counts[i & (i - 1)] + 1;
        return counts;
    }
}
