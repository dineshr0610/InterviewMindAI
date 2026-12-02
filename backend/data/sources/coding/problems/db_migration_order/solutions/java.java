import java.util.*;

class Solution {
    public String[] migrationOrder(String[] tables) {
        Map<String, Set<String>> deps = new HashMap<>();
        List<String> names = new ArrayList<>();
        for (String spec : tables) {
            int c = spec.indexOf(':');
            String name = c < 0 ? spec : spec.substring(0, c);
            Set<String> refs = new HashSet<>();
            if (c >= 0) for (String r : spec.substring(c + 1).split(",")) if (!r.isEmpty()) refs.add(r);
            deps.put(name, refs);
            names.add(name);
        }
        for (String n : names) {
            deps.get(n).removeIf(r -> !deps.containsKey(r) || r.equals(n));
        }
        int n = names.size();
        Collections.sort(names);
        Map<String, Integer> id = new HashMap<>();
        for (int i = 0; i < n; i++) id.put(names.get(i), i);
        boolean[][] reach = new boolean[n][n];
        for (String a : names) for (String b : deps.get(a)) reach[id.get(a)][id.get(b)] = true;
        // Kahn with a sorted ready set
        int[] indeg = new int[n];
        for (int i = 0; i < n; i++) indeg[i] = deps.get(names.get(i)).size();
        TreeSet<Integer> ready = new TreeSet<>();
        for (int i = 0; i < n; i++) if (indeg[i] == 0) ready.add(i);
        List<String> order = new ArrayList<>();
        while (!ready.isEmpty()) {
            int t = ready.pollFirst();
            order.add(names.get(t));
            for (int u = 0; u < n; u++) if (reach[u][t]) { if (--indeg[u] == 0) ready.add(u); }
        }
        if (order.size() == n) return order.toArray(new String[0]);
        // transitive closure (Floyd-Warshall) to find tables on cycles
        for (int k = 0; k < n; k++) for (int i = 0; i < n; i++) if (reach[i][k]) for (int j = 0; j < n; j++) if (reach[k][j]) reach[i][j] = true;
        List<String> out = new ArrayList<>();
        out.add("CYCLE");
        for (int i = 0; i < n; i++) {
            boolean onCycle = false;
            for (int j = 0; j < n && !onCycle; j++) if (j != i && reach[i][j] && reach[j][i]) onCycle = true;
            if (onCycle) out.add(names.get(i));
        }
        return out.toArray(new String[0]);
    }
}
