class Solution {
    public double[] linearRegressionFit(double[] xs, double[] ys) {
        int n = xs.length;
        double mx = 0, my = 0;
        for (int i = 0; i < n; i++) { mx += xs[i]; my += ys[i]; }
        mx /= n;
        my /= n;
        double sxx = 0, sxy = 0;
        for (int i = 0; i < n; i++) {
            sxx += (xs[i] - mx) * (xs[i] - mx);
            sxy += (xs[i] - mx) * (ys[i] - my);
        }
        boolean constant = true;
        for (int i = 1; i < n; i++) if (xs[i] != xs[0]) { constant = false; break; }
        if (constant) return new double[] {0.0, my};
        double slope = sxy / sxx;
        return new double[] {slope, my - slope * mx};
    }
}
