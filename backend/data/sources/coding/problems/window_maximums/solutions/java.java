import java.util.*;

class Solution {
    public int[] windowMaximums(int[] nums, int k) {
        int n = nums.length;
        if (k > n) return new int[0];
        int[] out = new int[n - k + 1];
        ArrayDeque<Integer> window = new ArrayDeque<>();
        for (int i = 0; i < n; i++) {
            while (!window.isEmpty() && nums[window.peekLast()] <= nums[i]) window.pollLast();
            window.addLast(i);
            if (window.peekFirst() <= i - k) window.pollFirst();
            if (i >= k - 1) out[i - k + 1] = nums[window.peekFirst()];
        }
        return out;
    }
}
