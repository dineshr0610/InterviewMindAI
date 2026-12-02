import java.util.*;

class Solution {
    public int treeHeight(int[] nodes) {
        if (nodes.length == 0 || nodes[0] == -1) return 0;
        List<Integer> depth = new ArrayList<>();
        depth.add(1);
        int best = 1, parent = 0, i = 1;
        while (i < nodes.length) {
            for (int side = 0; side < 2; side++, i++) {
                if (i < nodes.length && nodes[i] != -1) {
                    int d = depth.get(parent) + 1;
                    depth.add(d);
                    best = Math.max(best, d);
                }
            }
            parent++;
        }
        return best;
    }
}
