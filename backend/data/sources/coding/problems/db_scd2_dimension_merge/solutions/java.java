import java.util.*;

class Solution {
    public String[][] scd2Merge(String[][] dimension, String[][] source, String loadDate) {
        final String OPEN = "9999-12-31";
        List<String[]> rows = new ArrayList<>();
        Map<String, String[]> current = new HashMap<>();
        int nextSk = 0;
        for (String[] r : dimension) {
            String[] c = r.clone();
            rows.add(c);
            if (c[4].equals(OPEN)) current.put(c[1], c);
            nextSk = Math.max(nextSk, Integer.parseInt(c[0]));
        }
        nextSk++;
        TreeMap<String, String> incoming = new TreeMap<>();
        for (String[] s : source) incoming.put(s[0], s[1]);
        for (Map.Entry<String, String> e : incoming.entrySet()) {
            String[] cur = current.get(e.getKey());
            if (cur != null && cur[2].equals(e.getValue())) continue;
            if (cur != null) cur[4] = loadDate;
            rows.add(new String[]{String.valueOf(nextSk++), e.getKey(), e.getValue(), loadDate, OPEN});
        }
        for (Map.Entry<String, String[]> e : current.entrySet()) {
            if (!incoming.containsKey(e.getKey())) e.getValue()[4] = loadDate;
        }
        rows.sort((a, b) -> a[1].equals(b[1]) ? a[3].compareTo(b[3]) : a[1].compareTo(b[1]));
        return rows.toArray(new String[0][]);
    }
}
