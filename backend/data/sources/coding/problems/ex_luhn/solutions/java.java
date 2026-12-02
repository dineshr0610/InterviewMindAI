class Solution {
    public boolean luhnValid(String value) {
        int total = 0, count = 0;
        for (int i = value.length() - 1; i >= 0; i--) {
            char ch = value.charAt(i);
            if (ch == ' ') continue;
            if (ch < '0' || ch > '9') return false;
            int d = ch - '0';
            if (count % 2 == 1) {
                d *= 2;
                if (d > 9) d -= 9;
            }
            total += d;
            count++;
        }
        return count > 1 && total % 10 == 0;
    }
}
