class Solution {
    public String abbreviate(String phrase) {
        StringBuilder sb = new StringBuilder();
        boolean start = true;
        for (char ch : phrase.toCharArray()) {
            if (Character.isWhitespace(ch) || ch == '-') {
                start = true;
            } else if (Character.isLetter(ch) && start) {
                sb.append(Character.toUpperCase(ch));
                start = false;
            }
        }
        return sb.toString();
    }
}
