import java.util.*;

class Solution {
    private static List<long[]> merge(int[][] intervals, long lo, long hi) {
        List<long[]> clipped = new ArrayList<>();
        for (int[] iv : intervals) {
            long s = Math.max(iv[0], lo), e = Math.min(iv[1], hi);
            if (e > s) clipped.add(new long[]{s, e});
        }
        clipped.sort((a, b) -> a[0] != b[0] ? Long.compare(a[0], b[0]) : Long.compare(a[1], b[1]));
        List<long[]> merged = new ArrayList<>();
        for (long[] iv : clipped) {
            if (!merged.isEmpty() && iv[0] <= merged.get(merged.size() - 1)[1]) {
                long[] last = merged.get(merged.size() - 1);
                last[1] = Math.max(last[1], iv[1]);
            } else {
                merged.add(iv);
            }
        }
        return merged;
    }

    public long[] slaReport(int periodStart, int periodEnd, int[][] incidents, int[][] maintenance, int target) {
        List<long[]> outages = merge(incidents, periodStart, periodEnd);
        List<long[]> windows = merge(maintenance, periodStart, periodEnd);
        long eligible = (long) periodEnd - periodStart;
        for (long[] w : windows) eligible -= w[1] - w[0];
        long downtime = 0;
        for (long[] o : outages) downtime += o[1] - o[0];
        int i = 0, j = 0;
        while (i < outages.size() && j < windows.size()) {
            long lo = Math.max(outages.get(i)[0], windows.get(j)[0]);
            long hi = Math.min(outages.get(i)[1], windows.get(j)[1]);
            if (hi > lo) downtime -= hi - lo;
            if (outages.get(i)[1] < windows.get(j)[1]) i++; else j++;
        }
        if (eligible == 0) return new long[]{0, 0, 100000, 1};
        long up = eligible - downtime;
        return new long[]{eligible, downtime, up * 100000 / eligible, up * 100000 >= (long) target * eligible ? 1 : 0};
    }
}
