class Solution {
    public int binarySearch(int[] array, int value) {
        int lo = 0, hi = array.length - 1;
        while (lo <= hi) {
            int mid = lo + (hi - lo) / 2;
            if (array[mid] == value) return mid;
            if (array[mid] < value) lo = mid + 1;
            else hi = mid - 1;
        }
        return -1;
    }
}
