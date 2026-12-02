class Solution {
    private static int lowerBound(int[] a, int x) {
        int lo = 0, hi = a.length;
        while (lo < hi) { int mid = (lo + hi) >>> 1; if (a[mid] < x) lo = mid + 1; else hi = mid; }
        return lo;
    }

    public int[] rangeScanPages(int[] keys, int leafCapacity, int fanout, int[][] queries) {
        int leaves = Math.max(1, (keys.length + leafCapacity - 1) / leafCapacity);
        int height = 1;
        for (int nodes = leaves; nodes > 1; nodes = (nodes + fanout - 1) / fanout) height++;
        int[] out = new int[queries.length];
        for (int q = 0; q < queries.length; q++) {
            int lo = queries[q][0], hi = queries[q][1];
            int first = lowerBound(keys, lo);
            int last = hi == Integer.MAX_VALUE ? keys.length - 1 : lowerBound(keys, hi + 1) - 1;
            int leafPages = first > last ? 1 : last / leafCapacity - first / leafCapacity + 1;
            out[q] = height - 1 + leafPages;
        }
        return out;
    }
}
