import java.util.*;

class Solution {
    public int[] fewestCoins(int[] coins, int target) {
        int[] best = new int[target + 1];
        int[] last = new int[target + 1];
        Arrays.fill(best, Integer.MAX_VALUE);
        best[0] = 0;
        for (int amount = 1; amount <= target; amount++) {
            for (int c : coins) {
                if (c <= amount && best[amount - c] != Integer.MAX_VALUE && best[amount - c] + 1 < best[amount]) {
                    best[amount] = best[amount - c] + 1;
                    last[amount] = c;
                }
            }
        }
        int[] result = new int[best[target]];
        for (int i = 0, a = target; a > 0; i++) {
            result[i] = last[a];
            a -= last[a];
        }
        Arrays.sort(result);
        return result;
    }
}
