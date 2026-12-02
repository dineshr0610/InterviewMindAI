class Solution {
    public String[] transpose(String[] lines) {
        int n = lines.length;
        String[] padded = new String[n];
        int width = 0;
        for (int r = n - 1; r >= 0; r--) {
            width = Math.max(width, lines[r].length());
            StringBuilder sb = new StringBuilder(lines[r]);
            while (sb.length() < width) sb.append(' ');
            padded[r] = sb.toString();
        }
        String[] out = new String[width];
        for (int c = 0; c < width; c++) {
            StringBuilder sb = new StringBuilder();
            for (int r = 0; r < n; r++) if (c < padded[r].length()) sb.append(padded[r].charAt(c));
            out[c] = sb.toString();
        }
        return out;
    }
}
