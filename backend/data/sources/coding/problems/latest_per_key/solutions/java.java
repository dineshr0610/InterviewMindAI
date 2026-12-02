import java.util.*;

class Solution {
    public String[][] latestPerKey(String[][] rows) {
        TreeMap<String, Long> bestTime = new TreeMap<>();
        Map<String, String> value = new HashMap<>();
        for (String[] row : rows) {
            long t = Long.parseLong(row[1]);
            Long cur = bestTime.get(row[0]);
            if (cur == null || t > cur) {
                bestTime.put(row[0], t);
                value.put(row[0], row[2]);
            }
        }
        String[][] out = new String[bestTime.size()][];
        int i = 0;
        for (String key : bestTime.keySet()) out[i++] = new String[]{key, value.get(key)};
        return out;
    }
}
