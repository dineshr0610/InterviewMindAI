import java.util.*;

class Solution {
    public int[][] oneHotEncode(String[] values, String[] categories) {
        Map<String, Integer> index = new HashMap<>();
        for (int i = 0; i < categories.length; i++) index.put(categories[i], i);
        int[][] out = new int[values.length][categories.length];
        for (int i = 0; i < values.length; i++) {
            Integer c = index.get(values[i]);
            if (c != null) out[i][c] = 1;
        }
        return out;
    }
}
