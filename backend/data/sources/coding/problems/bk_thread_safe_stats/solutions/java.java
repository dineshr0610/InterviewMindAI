import java.util.*;

class RequestStats {
    private Map<String, long[]> data = new HashMap<>();

    public synchronized void record(String endpoint, long latencyMs) {
        long[] s = data.get(endpoint);
        if (s == null) data.put(endpoint, new long[]{1, latencyMs, latencyMs});
        else { s[0]++; s[1] += latencyMs; if (latencyMs > s[2]) s[2] = latencyMs; }
    }

    public synchronized Map<String, long[]> snapshot() {
        Map<String, long[]> copy = new HashMap<>();
        for (Map.Entry<String, long[]> e : data.entrySet()) copy.put(e.getKey(), e.getValue().clone());
        return copy;
    }

    public synchronized Map<String, long[]> reset() {
        Map<String, long[]> old = data;
        data = new HashMap<>();
        return old;
    }
}
