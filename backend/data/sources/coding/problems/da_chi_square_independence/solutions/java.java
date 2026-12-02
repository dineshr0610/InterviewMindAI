import java.util.*;

class Solution {
    public double[] chiSquareIndependence(int[][] table) {
        List<int[]> rows = new ArrayList<>();
        for (int[] r : table) {
            long s = 0;
            for (int x : r) s += x;
            if (s > 0) rows.add(r);
        }
        if (rows.isEmpty()) return new double[]{0.0, 0.0};
        int cols = rows.get(0).length;
        long[] colSum = new long[cols];
        for (int[] r : rows) for (int j = 0; j < cols; j++) colSum[j] += r[j];
        List<Integer> keep = new ArrayList<>();
        for (int j = 0; j < cols; j++) if (colSum[j] > 0) keep.add(j);
        if (rows.size() < 2 || keep.size() < 2) return new double[]{0.0, 0.0};
        long total = 0;
        long[] rowTot = new long[rows.size()];
        for (int i = 0; i < rows.size(); i++) {
            for (int j : keep) rowTot[i] += rows.get(i)[j];
            total += rowTot[i];
        }
        double chi2 = 0;
        for (int i = 0; i < rows.size(); i++) {
            for (int j : keep) {
                double exp = (double) rowTot[i] * colSum[j] / total;
                double d = rows.get(i)[j] - exp;
                chi2 += d * d / exp;
            }
        }
        return new double[]{chi2, (double) (rows.size() - 1) * (keep.size() - 1)};
    }
}
