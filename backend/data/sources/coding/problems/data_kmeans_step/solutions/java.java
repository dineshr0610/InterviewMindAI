class Solution {
    public double[][] kmeansStep(double[][] points, double[][] centroids) {
        int k = centroids.length, d = centroids[0].length;
        double[][] sums = new double[k][d];
        int[] counts = new int[k];
        for (double[] p : points) {
            int best = 0;
            double bestDist = Double.POSITIVE_INFINITY;
            for (int j = 0; j < k; j++) {
                double dist = 0;
                for (int t = 0; t < d; t++) dist += (p[t] - centroids[j][t]) * (p[t] - centroids[j][t]);
                if (dist < bestDist) { best = j; bestDist = dist; }
            }
            counts[best]++;
            for (int t = 0; t < d; t++) sums[best][t] += p[t];
        }
        double[][] out = new double[k][d];
        for (int j = 0; j < k; j++)
            for (int t = 0; t < d; t++) out[j][t] = counts[j] > 0 ? sums[j][t] / counts[j] : centroids[j][t];
        return out;
    }
}
