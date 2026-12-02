class Solution {
    public int[] debounceFireTimes(int[] events, int delay) {
        int count = 0;
        int[] tmp = new int[events.length];
        for (int i = 0; i < events.length; i++) {
            if (i == events.length - 1 || (long) events[i + 1] - events[i] >= delay) tmp[count++] = events[i] + delay;
        }
        return java.util.Arrays.copyOf(tmp, count);
    }
}
