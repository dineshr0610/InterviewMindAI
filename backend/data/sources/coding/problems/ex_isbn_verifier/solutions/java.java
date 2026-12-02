class Solution {
    public boolean isValidIsbn(String isbn) {
        int total = 0, position = 0;
        for (char ch : isbn.toCharArray()) {
            if (ch == '-') continue;
            if (position >= 10) return false;
            int value;
            if (ch >= '0' && ch <= '9') value = ch - '0';
            else if (ch == 'X' && position == 9) value = 10;
            else return false;
            total += value * (10 - position);
            position++;
        }
        return position == 10 && total % 11 == 0;
    }
}
