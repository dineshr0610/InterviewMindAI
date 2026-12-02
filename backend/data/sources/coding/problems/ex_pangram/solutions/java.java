class Solution {
    public boolean isPangram(String sentence) {
        int mask = 0;
        for (char ch : sentence.toCharArray()) {
            char c = Character.toLowerCase(ch);
            if (c >= 'a' && c <= 'z') mask |= 1 << (c - 'a');
        }
        return mask == (1 << 26) - 1;
    }
}
