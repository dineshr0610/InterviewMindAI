import java.util.*;

class Solution {
    public String[] latencyReport(String[] lines) {
        TreeMap<String, List<Integer>> latencies = new TreeMap<>();
        Map<String, Integer> errors = new HashMap<>();
        for (String line : lines) {
            String[] parts = line.split(" ", -1);
            if (parts.length != 4) continue;
            String method = parts[0], target = parts[1];
            if (method.isEmpty() || !target.startsWith("/") || !parts[2].matches("[0-9]{1,9}") || !parts[3].matches("[0-9]{1,9}")) continue;
            int q = target.indexOf('?');
            if (q >= 0) target = target.substring(0, q);
            StringBuilder path = new StringBuilder();
            for (String seg : target.split("/")) {
                if (seg.isEmpty()) continue;
                path.append('/').append(seg.matches("[0-9]+") ? "{id}" : seg);
            }
            String key = method + " " + (path.length() == 0 ? "/" : path.toString());
            latencies.computeIfAbsent(key, k -> new ArrayList<>()).add(Integer.parseInt(parts[3]));
            if (Integer.parseInt(parts[2]) >= 500) errors.merge(key, 1, Integer::sum);
        }
        List<String> out = new ArrayList<>();
        for (Map.Entry<String, List<Integer>> e : latencies.entrySet()) {
            List<Integer> v = e.getValue();
            Collections.sort(v);
            int rank = (95 * v.size() + 99) / 100;
            out.add(e.getKey() + " count=" + v.size() + " p95=" + v.get(rank - 1) + " errors=" + errors.getOrDefault(e.getKey(), 0));
        }
        return out.toArray(new String[0]);
    }
}
