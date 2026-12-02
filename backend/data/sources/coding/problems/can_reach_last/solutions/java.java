class Solution {
    public boolean canReachLast(int[] jumps) {
        long furthest = 0;
        for (int i = 0; i < jumps.length; i++) {
            if (i > furthest) return false;
            furthest = Math.max(furthest, (long) i + jumps[i]);
        }
        return true;
    }
}
