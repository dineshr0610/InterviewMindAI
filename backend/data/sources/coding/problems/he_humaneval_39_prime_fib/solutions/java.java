class Solution {
    private boolean isPrime(long p) {
        if (p < 2) return false;
        for (long d = 2; d * d <= p; d++) if (p % d == 0) return false;
        return true;
    }

    public int primeFib(int n) {
        long a = 0, b = 1;
        while (true) {
            long next = a + b;
            a = b;
            b = next;
            if (isPrime(a) && --n == 0) return (int) a;
        }
    }
}
