import java.util.*;

class Solution {
    public int[] cosineTopK(double[] query, double[][] docs, int k) {
        double qn = 0;
        for (double v : query) qn += v * v;
        qn = Math.sqrt(qn);
        int n = docs.length;
        double[] sim = new double[n];
        Integer[] idx = new Integer[n];
        for (int i = 0; i < n; i++) {
            double dn = 0, dot = 0;
            for (int t = 0; t < query.length; t++) { dn += docs[i][t] * docs[i][t]; dot += query[t] * docs[i][t]; }
            dn = Math.sqrt(dn);
            sim[i] = qn > 0 && dn > 0 ? dot / (qn * dn) : 0.0;
            idx[i] = i;
        }
        Arrays.sort(idx, (a, b) -> Math.abs(sim[a] - sim[b]) > 1e-9 ? Double.compare(sim[b], sim[a]) : Integer.compare(a, b));
        int m = Math.min(k, n);
        int[] out = new int[m];
        for (int i = 0; i < m; i++) out[i] = idx[i];
        return out;
    }
}
