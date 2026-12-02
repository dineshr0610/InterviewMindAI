class Solution {
    private static final int[] VALUES = {1, 3, 3, 2, 1, 4, 2, 4, 1, 8, 5, 1, 3, 1, 1, 3, 10, 1, 1, 1, 1, 4, 4, 8, 4, 10};

    public int scrabbleScore(String word) {
        int total = 0;
        for (char ch : word.toCharArray()) {
            char c = Character.toLowerCase(ch);
            if (c >= 'a' && c <= 'z') total += VALUES[c - 'a'];
        }
        return total;
    }
}
