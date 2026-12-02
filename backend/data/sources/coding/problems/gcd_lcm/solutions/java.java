class Solution {
    private static long gcd(long a, long b) {
        while (b != 0) {
            long t = a % b;
            a = b;
            b = t;
        }
        return a;
    }

    public long[] gcdLcm(int[] nums) {
        long g = 0, l = 1;
        for (int x : nums) {
            g = gcd(g, x);
            l = l / gcd(l, x) * x;
        }
        return new long[]{g, l};
    }
}
