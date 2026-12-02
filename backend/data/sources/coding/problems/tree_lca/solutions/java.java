import java.util.*;

class Solution {
    public int lowestCommonAncestor(int[] nodes, int a, int b) {
        List<Integer> vals = new ArrayList<>(), par = new ArrayList<>(), depth = new ArrayList<>();
        vals.add(nodes[0]); par.add(-1); depth.add(0);
        int parent = 0, i = 1;
        while (i < nodes.length) {
            for (int side = 0; side < 2; side++, i++) {
                if (i < nodes.length && nodes[i] != -1) {
                    vals.add(nodes[i]);
                    par.add(parent);
                    depth.add(depth.get(parent) + 1);
                }
            }
            parent++;
        }
        int x = vals.indexOf(a), y = vals.indexOf(b);
        while (depth.get(x) > depth.get(y)) x = par.get(x);
        while (depth.get(y) > depth.get(x)) y = par.get(y);
        while (x != y) { x = par.get(x); y = par.get(y); }
        return vals.get(x);
    }
}
