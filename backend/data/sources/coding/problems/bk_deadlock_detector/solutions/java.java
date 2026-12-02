import java.util.*;

class Solution {
    private final Map<String, String> holder = new HashMap<>();
    private final Map<String, ArrayDeque<String>> queues = new HashMap<>();
    private final Map<String, List<String>> held = new HashMap<>();
    private final Map<String, String> waiting = new HashMap<>();
    private final List<String> out = new ArrayList<>();

    private void free(String r) {
        holder.remove(r);
        ArrayDeque<String> q = queues.get(r);
        if (q != null && !q.isEmpty()) {
            String nxt = q.pollFirst();
            waiting.remove(nxt);
            holder.put(r, nxt);
            held.computeIfAbsent(nxt, k -> new ArrayList<>()).add(r);
            out.add(nxt + " granted " + r);
        }
    }

    public String[] lockManager(String[] events) {
        for (String ev : events) {
            String[] p = ev.split(" ");
            String t = p[0];
            if (p[1].equals("acquire")) {
                String r = p[2], h = holder.get(r);
                if (h == null) { holder.put(r, t); held.computeIfAbsent(t, k -> new ArrayList<>()).add(r); out.add(t + " granted " + r); }
                else if (h.equals(t)) out.add(t + " granted " + r);
                else {
                    queues.computeIfAbsent(r, k -> new ArrayDeque<>()).addLast(t);
                    waiting.put(t, r);
                    out.add(t + " waits " + r);
                    List<String> path = new ArrayList<>(List.of(t));
                    Set<String> seen = new HashSet<>(path);
                    String cur = h;
                    boolean cycle = false;
                    while (true) {
                        if (cur.equals(t)) { cycle = true; break; }
                        if (!waiting.containsKey(cur) || !seen.add(cur)) break;
                        path.add(cur);
                        cur = holder.get(waiting.get(cur));
                    }
                    if (cycle) {
                        path.sort(Comparator.comparingLong(x -> Long.parseLong(x.substring(1))));
                        out.add("deadlock " + String.join(",", path));
                        String victim = path.get(path.size() - 1);
                        out.add(victim + " aborted");
                        String wr = waiting.remove(victim);
                        if (wr != null) queues.get(wr).remove(victim);
                        List<String> hs = held.remove(victim);
                        if (hs != null) for (String res : hs) free(res);
                    }
                }
            } else if (p[1].equals("release")) {
                String r = p[2];
                if (!t.equals(holder.get(r))) { out.add(t + " error " + r); continue; }
                held.get(t).remove(r);
                out.add(t + " released " + r);
                free(r);
            } else {
                out.add(t + " committed");
                List<String> hs = held.remove(t);
                if (hs != null) for (String r : hs) { out.add(t + " released " + r); free(r); }
            }
        }
        return out.toArray(new String[0]);
    }
}
