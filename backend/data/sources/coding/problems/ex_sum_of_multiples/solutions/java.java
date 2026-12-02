class Solution {
    public int sumOfMultiples(int[] factors, int limit) {
        boolean[] marked = new boolean[limit];
        for (int f : factors) {
            if (f <= 0) continue;
            for (int m = f; m < limit; m += f) marked[m] = true;
        }
        int sum = 0;
        for (int i = 0; i < limit; i++) if (marked[i]) sum += i;
        return sum;
    }
}
