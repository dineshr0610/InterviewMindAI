import java.util.*;

class Solution {
    public double[] bootstrapMeanCi(int[] values, int resamples, int seed, int confidence) {
        int n = values.length;
        long state = seed;
        double[] means = new double[resamples];
        for (int b = 0; b < resamples; b++) {
            long total = 0;
            for (int i = 0; i < n; i++) {
                state = (state * 48271L) % 2147483647L;
                total += values[(int) (state % n)];
            }
            means[b] = (double) total / n;
        }
        Arrays.sort(means);
        int tail = (100 - confidence) * resamples / 200;
        return new double[]{means[tail], means[resamples - 1 - tail]};
    }
}
