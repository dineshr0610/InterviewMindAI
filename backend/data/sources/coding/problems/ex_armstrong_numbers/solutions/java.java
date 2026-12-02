class Solution {
    public boolean isArmstrongNumber(int number) {
        String digits = Integer.toString(number);
        int power = digits.length();
        long sum = 0;
        for (char ch : digits.toCharArray()) {
            long term = 1;
            for (int i = 0; i < power; i++) term *= (ch - '0');
            sum += term;
        }
        return sum == number;
    }
}
