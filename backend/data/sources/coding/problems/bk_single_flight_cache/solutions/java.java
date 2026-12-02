import java.util.*;

class Solution {
    public String[] simulateCache(int ttl, int stale, String[] loads, String[][] requests) {
        Map<String, Long> dur = new HashMap<>(), done = new HashMap<>(), flight = new HashMap<>();
        for (String l : loads) { int i = l.lastIndexOf(':'); dur.put(l.substring(0, i), Long.parseLong(l.substring(i + 1))); }
        List<String> out = new ArrayList<>();
        int started = 0;
        for (String[] r : requests) {
            long t = Long.parseLong(r[0]);
            String k = r[1];
            Long e = flight.get(k);
            if (e != null && e <= t) { done.put(k, e); flight.remove(k); e = null; }
            Long v = done.get(k);
            if (v != null && t < v + ttl) out.add("hit");
            else if (v != null && t < v + ttl + stale) {
                out.add("stale");
                if (e == null) { flight.put(k, t + dur.get(k)); started++; }
            } else if (e != null) out.add("wait " + e);
            else { long end = t + dur.get(k); flight.put(k, end); started++; out.add("load " + end); }
        }
        out.add("loads=" + started);
        return out.toArray(new String[0]);
    }
}
