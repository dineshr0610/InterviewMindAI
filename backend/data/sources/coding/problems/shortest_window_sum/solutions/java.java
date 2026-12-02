class Solution {
    public int shortestWindowSum(int[] nums, int target) {
        int best = Integer.MAX_VALUE, start = 0;
        long total = 0;
        for (int end = 0; end < nums.length; end++) {
            total += nums[end];
            while (total >= target) {
                best = Math.min(best, end - start + 1);
                total -= nums[start++];
            }
        }
        return best == Integer.MAX_VALUE ? 0 : best;
    }
}
