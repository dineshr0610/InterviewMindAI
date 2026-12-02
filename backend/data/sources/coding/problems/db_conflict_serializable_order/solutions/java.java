import java.util.*;

class Solution {
    public int[] conflictSerialOrder(String[] schedule) {
        Map<String, Set<Integer>> readers = new HashMap<>(), writers = new HashMap<>();
        Map<Integer, Set<Integer>> edges = new HashMap<>();
        TreeSet<Integer> txns = new TreeSet<>();
        for (String op : schedule) {
            char kind = op.charAt(0);
            int open = op.indexOf('(');
            int t = Integer.parseInt(op.substring(1, open));
            String item = op.substring(open + 1, op.length() - 1);
            txns.add(t);
            edges.computeIfAbsent(t, k -> new HashSet<>());
            Set<Integer> earlier = new HashSet<>(writers.getOrDefault(item, Set.of()));
            if (kind == 'W') earlier.addAll(readers.getOrDefault(item, Set.of()));
            for (int u : earlier) if (u != t) edges.computeIfAbsent(u, k -> new HashSet<>()).add(t);
            (kind == 'W' ? writers : readers).computeIfAbsent(item, k -> new HashSet<>()).add(t);
        }
        Map<Integer, Integer> indeg = new HashMap<>();
        for (int t : txns) indeg.put(t, 0);
        for (Set<Integer> vs : edges.values()) for (int v : vs) indeg.merge(v, 1, Integer::sum);
        PriorityQueue<Integer> ready = new PriorityQueue<>();
        for (int t : txns) if (indeg.get(t) == 0) ready.add(t);
        List<Integer> order = new ArrayList<>();
        while (!ready.isEmpty()) {
            int t = ready.poll();
            order.add(t);
            for (int v : edges.getOrDefault(t, Set.of())) if (indeg.merge(v, -1, Integer::sum) == 0) ready.add(v);
        }
        if (order.size() != txns.size()) return new int[0];
        return order.stream().mapToInt(Integer::intValue).toArray();
    }
}
