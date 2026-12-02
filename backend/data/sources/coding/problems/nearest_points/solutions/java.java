import java.util.*;

class Solution {
    private static long key(int[] p) {
        return (long) p[0] * p[0] + (long) p[1] * p[1];
    }

    private static int cmp(int[] a, int[] b) {
        int c = Long.compare(key(a), key(b));
        if (c != 0) return c;
        if (a[0] != b[0]) return Integer.compare(a[0], b[0]);
        return Integer.compare(a[1], b[1]);
    }

    public int[][] nearestPoints(int[][] points, int k) {
        PriorityQueue<int[]> heap = new PriorityQueue<>((a, b) -> cmp(b, a));  // max-heap of the k best
        for (int[] p : points) {
            heap.add(p);
            if (heap.size() > k) heap.poll();
        }
        int[][] out = new int[heap.size()][];
        for (int i = out.length - 1; i >= 0; i--) out[i] = heap.poll().clone();
        return out;
    }
}
