class Solution {
    public boolean isWoodall(int x) {
        for (int n = 1; n < 40; n++) {
            long w = (long) n * (1L << n) - 1;
            if (w == x) return true;
            if (w > x) return false;
        }
        return false;
    }
}
