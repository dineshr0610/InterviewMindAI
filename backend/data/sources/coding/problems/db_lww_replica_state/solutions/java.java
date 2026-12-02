import java.util.*;

class Solution {
    public String[] replicaState(String[] events, int asOf) {
        Map<String, String[]> winner = new HashMap<>();
        for (String e : events) {
            String[] p = e.split(" ");
            int ts = Integer.parseInt(p[1]);
            if (ts > asOf) continue;
            String[] cur = winner.get(p[2]);
            if (cur == null) { winner.put(p[2], p); continue; }
            int cts = Integer.parseInt(cur[1]);
            if (ts > cts || (ts == cts && p[0].compareTo(cur[0]) > 0)) winner.put(p[2], p);
        }
        List<String> keys = new ArrayList<>(winner.keySet());
        Collections.sort(keys);
        List<String> out = new ArrayList<>();
        for (String k : keys) {
            String v = winner.get(k)[3];
            if (!v.equals("DEL")) out.add(k + "=" + v);
        }
        return out.toArray(new String[0]);
    }
}
