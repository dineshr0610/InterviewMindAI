import java.util.*;

class Solution {
    public String[] gateway(String[] plans, String[] tenants, int globalCap, String[][] events) {
        Map<String, long[]> plan = new HashMap<>();
        for (String p : plans) { String[] s = p.split(":"); plan.put(s[0], new long[]{Long.parseLong(s[1]), Long.parseLong(s[2])}); }
        Map<String, long[]> limits = new HashMap<>();
        for (String x : tenants) { String[] s = x.split(":"); limits.put(s[0], plan.get(s[1])); }
        Map<String, String> inflight = new HashMap<>();
        Map<String, Long> count = new HashMap<>();
        Map<String, long[]> window = new HashMap<>(); // tenant -> {windowIndex, admitted}
        long total = 0;
        String[] out = new String[events.length];
        for (int i = 0; i < events.length; i++) {
            String[] ev = events[i];
            long t = Long.parseLong(ev[1]);
            if (ev[0].equals("end")) {
                String tn = inflight.remove(ev[2]);
                if (tn == null) out[i] = "ignored";
                else { count.merge(tn, -1L, Long::sum); total--; out[i] = "done"; }
                continue;
            }
            String tn = ev[2];
            long[] lim = limits.get(tn);
            if (lim == null) { out[i] = "401"; continue; }
            long w = t / 60000;
            long[] win = window.get(tn);
            if (win == null || win[0] != w) { win = new long[]{w, 0}; window.put(tn, win); }
            if (count.getOrDefault(tn, 0L) >= lim[1]) out[i] = "429 concurrency";
            else if (win[1] >= lim[0]) out[i] = "429 quota retry_after=" + ((w + 1) * 60000 - t);
            else if (total >= globalCap) out[i] = "503 overloaded";
            else {
                win[1]++;
                count.merge(tn, 1L, Long::sum);
                total++;
                inflight.put(ev[3], tn);
                out[i] = "200";
            }
        }
        return out;
    }
}
