class Solution {
    private boolean balanced(String s) {
        int depth = 0;
        for (int i = 0; i < s.length(); i++) {
            depth += s.charAt(i) == '(' ? 1 : -1;
            if (depth < 0) return false;
        }
        return depth == 0;
    }

    public String matchParens(String[] lst) {
        return balanced(lst[0] + lst[1]) || balanced(lst[1] + lst[0]) ? "Yes" : "No";
    }
}
