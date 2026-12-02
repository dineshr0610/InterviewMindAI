class Solution {
    public String[] annotate(String[] minefield) {
        int rows = minefield.length;
        String[] out = new String[rows];
        for (int r = 0; r < rows; r++) {
            StringBuilder sb = new StringBuilder();
            for (int c = 0; c < minefield[r].length(); c++) {
                if (minefield[r].charAt(c) == '*') {
                    sb.append('*');
                    continue;
                }
                int count = 0;
                for (int nr = Math.max(0, r - 1); nr <= Math.min(rows - 1, r + 1); nr++)
                    for (int nc = Math.max(0, c - 1); nc <= Math.min(minefield[nr].length() - 1, c + 1); nc++)
                        if (minefield[nr].charAt(nc) == '*') count++;
                sb.append(count == 0 ? ' ' : (char) ('0' + count));
            }
            out[r] = sb.toString();
        }
        return out;
    }
}
