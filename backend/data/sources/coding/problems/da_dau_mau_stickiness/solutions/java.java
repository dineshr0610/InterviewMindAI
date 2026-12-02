import java.util.*;

class Solution {
    public double[] dauMauStickiness(String[][] events, String month) {
        int year = Integer.parseInt(month.substring(0, 4)), mon = Integer.parseInt(month.substring(5, 7));
        int days = java.time.YearMonth.of(year, mon).lengthOfMonth();
        Set<String> dayUser = new HashSet<>();
        Set<String> monthly = new HashSet<>();
        for (String[] e : events) {
            if (!e[1].startsWith(month)) continue;
            dayUser.add(e[1] + "\u0000" + e[0]);
            monthly.add(e[0]);
        }
        double avgDau = (double) dayUser.size() / days;
        int mau = monthly.size();
        return new double[]{avgDau, mau, mau == 0 ? 0.0 : avgDau / mau};
    }
}
