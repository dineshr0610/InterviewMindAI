class Solution {
    public String removeOcc(String s, String ch) {
        int first = s.indexOf(ch);
        if (first < 0) return s;
        int last = s.lastIndexOf(ch);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            if (i != first && i != last) sb.append(s.charAt(i));
        }
        return sb.toString();
    }
}
