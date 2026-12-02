class Solution {
    public double[] scaleFeatures(double[] values, String method) {
        int n = values.length;
        double[] out = new double[n];
        if (n == 0) return out;
        if (method.equals("minmax")) {
            double lo = values[0], hi = values[0];
            for (double v : values) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
            if (hi == lo) return out;
            for (int i = 0; i < n; i++) out[i] = (values[i] - lo) / (hi - lo);
            return out;
        }
        boolean constant = true;
        for (double v : values) if (v != values[0]) { constant = false; break; }
        if (constant) return out;
        double sum = 0;
        for (double v : values) sum += v;
        double mean = sum / n, sq = 0;
        for (double v : values) sq += (v - mean) * (v - mean);
        double std = Math.sqrt(sq / n);
        for (int i = 0; i < n; i++) out[i] = (values[i] - mean) / std;
        return out;
    }
}
