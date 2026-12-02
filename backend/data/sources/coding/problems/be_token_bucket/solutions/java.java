class Solution {
    public boolean[] tokenBucket(int capacity, int refillPerSec, int[] timestamps, int[] costs) {
        long full = capacity * 1000L;
        long level = full;
        long last = timestamps.length > 0 ? timestamps[0] : 0;
        boolean[] out = new boolean[timestamps.length];
        for (int i = 0; i < timestamps.length; i++) {
            level = Math.min(full, level + (timestamps[i] - last) * (long) refillPerSec);
            last = timestamps[i];
            long need = costs[i] * 1000L;
            if (level >= need) {
                level -= need;
                out[i] = true;
            }
        }
        return out;
    }
}
