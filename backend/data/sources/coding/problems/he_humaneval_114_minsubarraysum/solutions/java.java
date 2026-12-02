class Solution {
    public long minSubArraySum(long[] nums) {
        long best = nums[0], cur = nums[0];
        for (int i = 1; i < nums.length; i++) {
            cur = Math.min(nums[i], cur + nums[i]);
            best = Math.min(best, cur);
        }
        return best;
    }
}
