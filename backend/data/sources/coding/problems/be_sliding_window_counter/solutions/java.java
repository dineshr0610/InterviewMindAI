import java.util.*;

class Solution {
    public boolean[] slidingWindowCounter(int limit, int window, String[] clients, int[] timestamps) {
        Map<String, long[]> state = new HashMap<>();
        boolean[] out = new boolean[clients.length];
        for (int i = 0; i < clients.length; i++) {
            long t = timestamps[i];
            long index = t / window;
            long[] s = state.get(clients[i]);
            if (s == null) {
                s = new long[]{index, 0, 0};
                state.put(clients[i], s);
            } else if (index == s[0] + 1) {
                s[2] = s[1];
                s[1] = 0;
                s[0] = index;
            } else if (index > s[0] + 1) {
                s[0] = index;
                s[1] = 0;
                s[2] = 0;
            }
            long elapsed = t - index * window;
            boolean ok = s[2] * (window - elapsed) + s[1] * window < (long) limit * window;
            if (ok) s[1]++;
            out[i] = ok;
        }
        return out;
    }
}
