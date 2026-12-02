import java.util.*;

class Solution {
    public double rocAuc(int[] labels, double[] scores) {
        int n = labels.length;
        long pos = 0;
        for (int y : labels) if (y == 1) pos++;
        long neg = n - pos;
        if (pos == 0 || neg == 0) return -1.0;
        Integer[] order = new Integer[n];
        for (int i = 0; i < n; i++) order[i] = i;
        Arrays.sort(order, (a, b) -> Double.compare(scores[a], scores[b]));
        double rankSum = 0;
        for (int i = 0; i < n; ) {
            int j = i;
            while (j + 1 < n && scores[order[j + 1]] == scores[order[i]]) j++;
            double avg = (i + j) / 2.0 + 1;
            for (int k = i; k <= j; k++) if (labels[order[k]] == 1) rankSum += avg;
            i = j + 1;
        }
        return (rankSum - pos * (pos + 1) / 2.0) / ((double) pos * neg);
    }
}
