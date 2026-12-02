class Solution {
    public double[] precisionRecall(int[] yTrue, int[] yPred) {
        int tp = 0, fp = 0, fn = 0;
        for (int i = 0; i < yTrue.length; i++) {
            if (yTrue[i] == 1 && yPred[i] == 1) tp++;
            else if (yTrue[i] == 0 && yPred[i] == 1) fp++;
            else if (yTrue[i] == 1 && yPred[i] == 0) fn++;
        }
        double p = tp + fp > 0 ? (double) tp / (tp + fp) : 0.0;
        double r = tp + fn > 0 ? (double) tp / (tp + fn) : 0.0;
        return new double[]{Math.round(p * 1000) / 1000.0, Math.round(r * 1000) / 1000.0};
    }
}
