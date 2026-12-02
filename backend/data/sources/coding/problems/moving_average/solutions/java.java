class Solution {
    public double[] movingAverage(double[] values, int k) {
        if (k <= 0 || k > values.length) return new double[0];
        double[] out = new double[values.length - k + 1];
        double window = 0;
        for (int i = 0; i < k; i++) window += values[i];
        out[0] = Math.round(window / k * 100) / 100.0;
        for (int i = k; i < values.length; i++) {
            window += values[i] - values[i - k];
            out[i - k + 1] = Math.round(window / k * 100) / 100.0;
        }
        return out;
    }
}
