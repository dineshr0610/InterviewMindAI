class Solution {
    public int mostSimilar(double[] query, double[][] documents) {
        double qn = 0;
        for (double x : query) qn += x * x;
        qn = Math.sqrt(qn);
        int best = -1;
        double bestScore = -2;
        for (int i = 0; i < documents.length; i++) {
            double dn = 0, dot = 0;
            for (int j = 0; j < query.length; j++) {
                dn += documents[i][j] * documents[i][j];
                dot += documents[i][j] * query[j];
            }
            dn = Math.sqrt(dn);
            if (qn == 0 || dn == 0) continue;
            double score = dot / (qn * dn);
            if (score > bestScore + 1e-9) {   // within 1e-9 counts as a tie
                bestScore = score;
                best = i;
            }
        }
        return best;
    }
}
