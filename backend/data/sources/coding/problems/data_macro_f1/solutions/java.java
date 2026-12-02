import java.util.*;

class Solution {
    public double macroF1(int[] yTrue, int[] yPred) {
        Map<Integer, Integer> tp = new HashMap<>(), fp = new HashMap<>(), fn = new HashMap<>();
        Set<Integer> labels = new HashSet<>();
        for (int i = 0; i < yTrue.length; i++) {
            labels.add(yTrue[i]);
            labels.add(yPred[i]);
            if (yTrue[i] == yPred[i]) tp.merge(yTrue[i], 1, Integer::sum);
            else { fp.merge(yPred[i], 1, Integer::sum); fn.merge(yTrue[i], 1, Integer::sum); }
        }
        double total = 0;
        for (int c : labels) {
            int a = tp.getOrDefault(c, 0), b = fp.getOrDefault(c, 0), d = fn.getOrDefault(c, 0);
            double p = a + b > 0 ? (double) a / (a + b) : 0;
            double r = a + d > 0 ? (double) a / (a + d) : 0;
            total += p + r > 0 ? 2 * p * r / (p + r) : 0;
        }
        return total / labels.size();
    }
}
