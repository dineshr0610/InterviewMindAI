import java.util.*;

class Solution {
    private static String money(long c) {
        return String.format(java.util.Locale.ROOT, "%,d.%02d", c / 100, c % 100);
    }

    public String[][] salesReport(String[][] orders) {
        Map<String, long[]> agg = new HashMap<>();
        for (String[] o : orders) {
            long[] a = agg.computeIfAbsent(o[0], k -> new long[2]);
            a[0] += 1;
            a[1] += Long.parseLong(o[1]);
        }
        long totalOrders = 0, total = 0;
        for (long[] a : agg.values()) { totalOrders += a[0]; total += a[1]; }
        List<String> regions = new ArrayList<>(agg.keySet());
        regions.sort((x, y) -> {
            int c = Long.compare(agg.get(y)[1], agg.get(x)[1]);
            return c != 0 ? c : x.compareTo(y);
        });
        List<String[]> out = new ArrayList<>();
        out.add(new String[]{"Region", "Orders", "Revenue", "Avg Order", "Share"});
        for (String r : regions) {
            long n = agg.get(r)[0], c = agg.get(r)[1];
            String share = "0.0%";
            if (total != 0) {
                long t = (2000 * c + total) / (2 * total);
                share = (t / 10) + "." + (t % 10) + "%";
            }
            out.add(new String[]{r, String.valueOf(n), money(c), money((2 * c + n) / (2 * n)), share});
        }
        long avgAll = totalOrders == 0 ? 0 : (2 * total + totalOrders) / (2 * totalOrders);
        out.add(new String[]{"TOTAL", String.valueOf(totalOrders), money(total), money(avgAll), total != 0 ? "100.0%" : "0.0%"});
        return out.toArray(new String[0][]);
    }
}
