import java.time.LocalDate;
import java.util.*;

class Solution {
    public String[][] buildScd2(String[][] snapshots) {
        TreeMap<String, TreeMap<String, String[]>> per = new TreeMap<>();
        for (String[] s : snapshots) per.computeIfAbsent(s[1], k -> new TreeMap<>()).put(s[0], new String[]{s[2], s[3]});
        List<String[]> out = new ArrayList<>();
        for (Map.Entry<String, TreeMap<String, String[]>> e : per.entrySet()) {
            List<String[]> versions = new ArrayList<>();
            for (Map.Entry<String, String[]> snap : e.getValue().entrySet()) {
                String[] attrs = snap.getValue();
                String[] last = versions.isEmpty() ? null : versions.get(versions.size() - 1);
                if (last == null || !last[1].equals(attrs[0]) || !last[2].equals(attrs[1]))
                    versions.add(new String[]{snap.getKey(), attrs[0], attrs[1]});
            }
            for (int i = 0; i < versions.size(); i++) {
                String[] v = versions.get(i);
                boolean isLast = i == versions.size() - 1;
                String end = isLast ? "9999-12-31" : LocalDate.parse(versions.get(i + 1)[0]).minusDays(1).toString();
                out.add(new String[]{e.getKey(), String.valueOf(i + 1), v[1], v[2], v[0], end, isLast ? "Y" : "N"});
            }
        }
        return out.toArray(new String[0][]);
    }
}
