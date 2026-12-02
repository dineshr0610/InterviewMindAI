import java.util.*;

class Solution {
    private static double quantile(double[] s, double q) {
        int n = s.length;
        double pos = (n - 1) * q;
        int lo = (int) Math.floor(pos);
        if (lo + 1 >= n) return s[lo];
        return s[lo] + (s[lo + 1] - s[lo]) * (pos - lo);
    }

    public int[] iqrOutliers(double[] values) {
        double[] s = values.clone();
        Arrays.sort(s);
        double q1 = quantile(s, 0.25), q3 = quantile(s, 0.75), iqr = q3 - q1;
        double low = q1 - 1.5 * iqr, high = q3 + 1.5 * iqr;
        List<Integer> out = new ArrayList<>();
        for (int i = 0; i < values.length; i++) if (values[i] < low || values[i] > high) out.add(i);
        int[] r = new int[out.size()];
        for (int i = 0; i < r.length; i++) r[i] = out.get(i);
        return r;
    }
}
