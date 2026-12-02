import java.util.*;

class Solution {
    public double[] subscriptionKpis(String[][] subscriptions, String month) {
        int y = Integer.parseInt(month.substring(0, 4)), m = Integer.parseInt(month.substring(5, 7)) - 1;
        if (m == 0) { y--; m = 12; }
        String prev = String.format("%04d-%02d", y, m);
        Set<String> before = new HashSet<>(), now = new HashSet<>();
        long cents = 0;
        for (String[] s : subscriptions) {
            if (active(s[1], s[2], prev)) before.add(s[0]);
            if (active(s[1], s[2], month)) { now.add(s[0]); cents += Long.parseLong(s[3]); }
        }
        int churned = 0;
        for (String u : before) if (!now.contains(u)) churned++;
        double mrr = cents / 100.0;
        return new double[]{before.size(), churned, before.isEmpty() ? 0 : (double) churned / before.size(), mrr,
                            now.isEmpty() ? 0 : mrr / now.size()};
    }

    private static boolean active(String start, String end, String month) {
        return start.compareTo(month) <= 0 && (end.isEmpty() || month.compareTo(end) <= 0);
    }
}
