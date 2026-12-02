import java.util.*;

class Solution {
    public String[] lockManager(String[] requests) {
        // per transaction: item -> 'S' or 'X'
        Map<String, Map<String, Character>> held = new HashMap<>();
        Set<String> shrinking = new HashSet<>();
        List<String> out = new ArrayList<>();
        for (String req : requests) {
            String[] p = req.split(" ");
            String t = p[0], op = p[1];
            Map<String, Character> mine = held.computeIfAbsent(t, k -> new HashMap<>());
            if (op.equals("C")) { mine.clear(); shrinking.remove(t); out.add("COMMITTED"); continue; }
            String item = p[2];
            Character mode = mine.get(item);
            if (op.equals("U")) {
                if (mode != null) { mine.remove(item); shrinking.add(t); out.add("RELEASED"); }
                else out.add("NOT_HELD");
                continue;
            }
            if (shrinking.contains(t)) { out.add("VIOLATION"); continue; }
            List<Integer> conflict = new ArrayList<>();
            for (Map.Entry<String, Map<String, Character>> e : held.entrySet()) {
                if (e.getKey().equals(t)) continue;
                Character m = e.getValue().get(item);
                if (m == null) continue;
                if (op.equals("X") || m == 'X') conflict.add(Integer.parseInt(e.getKey().substring(1)));
            }
            if (op.equals("S")) {
                if (mode != null) out.add("ALREADY_HELD");
                else if (!conflict.isEmpty()) out.add("DENIED T" + conflict.get(0));
                else { mine.put(item, 'S'); out.add("GRANTED"); }
            } else {
                if (mode != null && mode == 'X') { out.add("ALREADY_HELD"); continue; }
                if (!conflict.isEmpty()) {
                    Collections.sort(conflict);
                    StringBuilder sb = new StringBuilder("DENIED ");
                    for (int i = 0; i < conflict.size(); i++) { if (i > 0) sb.append(','); sb.append('T').append(conflict.get(i)); }
                    out.add(sb.toString());
                } else {
                    mine.put(item, 'X');
                    out.add(mode != null ? "UPGRADED" : "GRANTED");
                }
            }
        }
        return out.toArray(new String[0]);
    }
}
