class Solution {
    private boolean isPrime(int p) {
        if (p < 2) return false;
        for (long d = 2; d * d <= p; d++) if (p % d == 0) return false;
        return true;
    }

    public int largestPrimeDigitSum(int[] lst) {
        int best = 0;
        for (int x : lst) if (x > best && isPrime(x)) best = x;
        int sum = 0;
        while (best > 0) { sum += best % 10; best /= 10; }
        return sum;
    }
}
