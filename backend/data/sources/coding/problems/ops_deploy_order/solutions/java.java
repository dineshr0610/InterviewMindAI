import java.util.*;

class Solution {
    public String[] deployOrder(String[] services, String[][] deps) {
        Set<String> known = new HashSet<>(Arrays.asList(services));
        TreeSet<String> missing = new TreeSet<>();
        for (String[] row : deps) for (String name : row) if (!known.contains(name)) missing.add(name);
        if (!missing.isEmpty()) {
            List<String> out = new ArrayList<>();
            out.add("MISSING");
            out.addAll(missing);
            return out.toArray(new String[0]);
        }
        Map<String, Set<String>> dependents = new HashMap<>();
        Map<String, Integer> indegree = new HashMap<>();
        for (String s : services) { dependents.put(s, new HashSet<>()); indegree.put(s, 0); }
        for (String[] row : deps) {
            if (dependents.get(row[1]).add(row[0])) indegree.merge(row[0], 1, Integer::sum);
        }
        PriorityQueue<String> ready = new PriorityQueue<>();
        for (String s : services) if (indegree.get(s) == 0) ready.add(s);
        List<String> order = new ArrayList<>();
        while (!ready.isEmpty()) {
            String s = ready.poll();
            order.add(s);
            for (String t : dependents.get(s)) {
                int d = indegree.merge(t, -1, Integer::sum);
                if (d == 0) ready.add(t);
            }
        }
        if (order.size() == services.length) return order.toArray(new String[0]);
        TreeSet<String> onCycle = new TreeSet<>();
        for (String s : services) {
            Set<String> seen = new HashSet<>();
            Deque<String> stack = new ArrayDeque<>(dependents.get(s));
            while (!stack.isEmpty()) {
                String x = stack.pop();
                if (x.equals(s)) { onCycle.add(s); break; }
                if (seen.add(x)) stack.addAll(dependents.get(x));
            }
        }
        List<String> out = new ArrayList<>();
        out.add("CYCLE");
        out.addAll(onCycle);
        return out.toArray(new String[0]);
    }
}
