import java.util.*;

class Solution {
    public String[] consume(int window, String[][] deliveries) {
        Set<String> seen = new HashSet<>();
        ArrayDeque<String> order = new ArrayDeque<>();
        TreeMap<String, Long> balances = new TreeMap<>();
        int applied = 0, skipped = 0;
        for (String[] d : deliveries) {
            if (seen.contains(d[0])) { skipped++; continue; }
            balances.merge(d[1], Long.parseLong(d[2]), Long::sum);
            applied++;
            seen.add(d[0]);
            order.addLast(d[0]);
            if (order.size() > window) seen.remove(order.pollFirst());
        }
        List<String> out = new ArrayList<>();
        for (Map.Entry<String, Long> e : balances.entrySet()) out.add(e.getKey() + " " + e.getValue());
        out.add("applied=" + applied + " skipped=" + skipped);
        return out.toArray(new String[0]);
    }
}
