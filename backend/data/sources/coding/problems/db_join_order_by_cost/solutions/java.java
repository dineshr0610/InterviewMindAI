import java.util.*;

class Solution {
    public String[] bestJoinOrder(String[] tables, int[] rows, String[] predicates) {
        int n = tables.length;
        Map<String, Integer> idx = new HashMap<>();
        for (int i = 0; i < n; i++) idx.put(tables[i], i);
        int m = predicates.length;
        int[] pa = new int[m], pb = new int[m];
        double[] pd = new double[m];
        int[] adj = new int[n];
        for (int k = 0; k < m; k++) {
            String[] p = predicates[k].split(" ");
            pa[k] = idx.get(p[0]); pb[k] = idx.get(p[1]); pd[k] = Double.parseDouble(p[2]);
            adj[pa[k]] |= 1 << pb[k];
            adj[pb[k]] |= 1 << pa[k];
        }
        int full = (1 << n) - 1;
        double[] size = new double[full + 1];
        for (int s = 1; s <= full; s++) {
            double v = 1.0;
            for (int i = 0; i < n; i++) if ((s >> i & 1) == 1) v *= rows[i];
            for (int k = 0; k < m; k++) if ((s >> pa[k] & 1) == 1 && (s >> pb[k] & 1) == 1) v /= pd[k];
            size[s] = v;
        }
        double[] cost = new double[full + 1];
        List<List<String>> order = new ArrayList<>();
        for (int s = 0; s <= full; s++) order.add(null);
        for (int i = 0; i < n; i++) order.set(1 << i, new ArrayList<>(List.of(tables[i])));
        Integer[] bySize = new Integer[full];
        for (int s = 1; s <= full; s++) bySize[s - 1] = s;
        Arrays.sort(bySize, Comparator.comparingInt(Integer::bitCount));
        for (int s : bySize) {
            if (order.get(s) == null || s == full) continue;
            for (int j = 0; j < n; j++) {
                if ((s >> j & 1) == 1 || (adj[j] & s) == 0) continue;
                int t = s | 1 << j;
                double c = cost[s] + size[t];
                List<String> o = new ArrayList<>(order.get(s));
                o.add(tables[j]);
                boolean take;
                if (order.get(t) == null) take = true;
                else {
                    double tol = 1e-9 * Math.max(1.0, Math.max(Math.abs(c), Math.abs(cost[t])));
                    if (Math.abs(c - cost[t]) > tol) take = c < cost[t];
                    else take = compare(o, order.get(t)) < 0;
                }
                if (take) { cost[t] = c; order.set(t, o); }
            }
        }
        return order.get(full).toArray(new String[0]);
    }

    private static int compare(List<String> a, List<String> b) {
        for (int i = 0; i < Math.min(a.size(), b.size()); i++) {
            int c = a.get(i).compareTo(b.get(i));
            if (c != 0) return c;
        }
        return Integer.compare(a.size(), b.size());
    }
}
