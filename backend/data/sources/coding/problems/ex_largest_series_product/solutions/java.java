class Solution {
    public int largestProduct(String digits, int span) {
        int best = 0;
        for (int start = 0; start + span <= digits.length(); start++) {
            int product = 1;
            for (int i = start; i < start + span; i++) product *= digits.charAt(i) - '0';
            best = Math.max(best, product);
        }
        return best;
    }
}
