class Solution {
    public String atbashEncode(String phrase) {
        StringBuilder sb = new StringBuilder();
        int kept = 0;
        for (char ch : phrase.toCharArray()) {
            char c = Character.toLowerCase(ch);
            char out;
            if (c >= 'a' && c <= 'z') out = (char) ('z' - (c - 'a'));
            else if (c >= '0' && c <= '9') out = c;
            else continue;
            if (kept > 0 && kept % 5 == 0) sb.append(' ');
            sb.append(out);
            kept++;
        }
        return sb.toString();
    }
}
