import java.util.*;

class Solution {
    private static double median(double[] xs) {
        double[] s = xs.clone();
        Arrays.sort(s);
        int n = s.length;
        return n % 2 == 1 ? s[n / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
    }

    public int[] madAnomalies(double[] values, int window, double threshold) {
        List<Integer> out = new ArrayList<>();
        for (int i = window; i < values.length; i++) {
            double[] hist = Arrays.copyOfRange(values, i - window, i);
            double med = median(hist);
            double[] dev = new double[window];
            for (int k = 0; k < window; k++) dev[k] = Math.abs(hist[k] - med);
            double mad = median(dev);
            if (mad == 0) {
                if (values[i] != med) out.add(i);
            } else if (Math.abs(0.6745 * (values[i] - med) / mad) > threshold) {
                out.add(i);
            }
        }
        return out.stream().mapToInt(Integer::intValue).toArray();
    }
}
