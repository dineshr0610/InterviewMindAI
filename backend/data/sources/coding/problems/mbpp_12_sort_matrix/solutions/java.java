import java.util.Arrays;

class Solution {
    public int[][] sortMatrix(int[][] m) {
        Integer[] order = new Integer[m.length];
        long[] sums = new long[m.length];
        for (int i = 0; i < m.length; i++) {
            order[i] = i;
            for (int v : m[i]) sums[i] += v;
        }
        Arrays.sort(order, (a, b) -> Long.compare(sums[a], sums[b]));
        int[][] out = new int[m.length][];
        for (int i = 0; i < m.length; i++) out[i] = m[order[i]];
        return out;
    }
}
