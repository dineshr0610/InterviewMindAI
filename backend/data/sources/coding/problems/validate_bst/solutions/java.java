import java.util.*;

class Solution {
    public boolean isValidBst(int[] nodes) {
        if (nodes.length == 0 || nodes[0] == -1) return true;
        List<long[]> info = new ArrayList<>();  // value, lower bound (exclusive), upper bound (exclusive)
        info.add(new long[]{nodes[0], Long.MIN_VALUE, Long.MAX_VALUE});
        int parent = 0, i = 1;
        while (i < nodes.length) {
            long[] p = info.get(parent);
            for (int side = 0; side < 2; side++, i++) {
                if (i < nodes.length && nodes[i] != -1) {
                    long v = nodes[i];
                    long lo = side == 0 ? p[1] : p[0];
                    long hi = side == 0 ? p[0] : p[2];
                    if (v <= lo || v >= hi) return false;
                    info.add(new long[]{v, lo, hi});
                }
            }
            parent++;
        }
        return true;
    }
}
