import java.util.*;

class Solution {
    public int[][] confusionMatrix(String[] yTrue, String[] yPred, String[] classes) {
        Map<String, Integer> index = new HashMap<>();
        for (int i = 0; i < classes.length; i++) index.put(classes[i], i);
        int[][] m = new int[classes.length][classes.length];
        for (int i = 0; i < yTrue.length; i++) {
            Integer a = index.get(yTrue[i]), b = index.get(yPred[i]);
            if (a != null && b != null) m[a][b]++;
        }
        return m;
    }
}
