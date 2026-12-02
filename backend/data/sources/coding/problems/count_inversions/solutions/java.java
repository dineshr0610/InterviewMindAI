class Solution {
    public long countInversions(int[] nums) {
        int[] arr = nums.clone();
        int[] buf = new int[arr.length];
        return sort(arr, buf, 0, arr.length);
    }

    private long sort(int[] a, int[] buf, int lo, int hi) {
        if (hi - lo < 2) return 0;
        int mid = (lo + hi) >>> 1;
        long count = sort(a, buf, lo, mid) + sort(a, buf, mid, hi);
        int i = lo, j = mid, k = lo;
        while (i < mid && j < hi) {
            if (a[i] <= a[j]) buf[k++] = a[i++];
            else {
                buf[k++] = a[j++];
                count += mid - i;
            }
        }
        while (i < mid) buf[k++] = a[i++];
        while (j < hi) buf[k++] = a[j++];
        System.arraycopy(buf, lo, a, lo, hi - lo);
        return count;
    }
}
