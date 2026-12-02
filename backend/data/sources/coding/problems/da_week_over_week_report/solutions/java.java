import java.time.LocalDate;
import java.util.*;

class Solution {
    public String[][] weekOverWeek(String[][] rows, String weekStart) {
        LocalDate start = LocalDate.parse(weekStart);
        TreeMap<String, long[]> totals = new TreeMap<>();
        for (String[] r : rows) {
            LocalDate d = LocalDate.parse(r[0]);
            long diff = d.toEpochDay() - start.toEpochDay();
            int slot = diff >= 0 && diff <= 6 ? 0 : (diff >= -7 && diff < 0 ? 1 : -1);
            if (slot < 0) continue;
            totals.computeIfAbsent(r[1], k -> new long[2])[slot] += Long.parseLong(r[2]);
        }
        List<String[]> out = new ArrayList<>();
        for (Map.Entry<String, long[]> e : totals.entrySet()) {
            long c = e.getValue()[0], p = e.getValue()[1];
            String change = "n/a";
            if (p != 0) {
                long num = (c - p) * 1000;
                long tenths = (2 * Math.abs(num) + p) / (2 * p);
                change = tenths == 0 ? "0.0%" : (num > 0 ? "+" : "-") + (tenths / 10) + "." + (tenths % 10) + "%";
            }
            out.add(new String[]{e.getKey(), String.valueOf(c), String.valueOf(p), change});
        }
        return out.toArray(new String[0][]);
    }
}
