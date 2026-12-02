class Solution {
    public int digits(int n) {
        int product = 1;
        boolean seen = false;
        while (n > 0) {
            int d = n % 10;
            if (d % 2 == 1) {
                product *= d;
                seen = true;
            }
            n /= 10;
        }
        return seen ? product : 0;
    }
}
