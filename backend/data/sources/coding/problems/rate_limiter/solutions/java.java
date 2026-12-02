import java.util.*;

class Solution {
    public boolean[] allowedRequests(int[] timestamps, int limit, int window) {
        ArrayDeque<Long> recent = new ArrayDeque<>();
        boolean[] out = new boolean[timestamps.length];
        for (int i = 0; i < timestamps.length; i++) {
            long t = timestamps[i];
            while (!recent.isEmpty() && recent.peekFirst() <= t - window) recent.pollFirst();
            if (recent.size() < limit) {
                recent.addLast(t);
                out[i] = true;
            }
        }
        return out;
    }
}
