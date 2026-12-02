class Solution {
    public boolean isNested(String brackets) {
        int n = brackets.length(), second = -1, seen = 0;
        for (int i = 0; i < n && second < 0; i++) {
            if (brackets.charAt(i) == '[' && ++seen == 2) second = i;
        }
        if (second < 0) return false;
        int closes = 0;
        for (int i = n - 1; i > second; i--) {
            if (brackets.charAt(i) == ']' && ++closes == 2) return true;
        }
        return false;
    }
}
