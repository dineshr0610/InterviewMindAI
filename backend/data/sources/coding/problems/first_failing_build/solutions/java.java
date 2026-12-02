class Solution {
    public int firstFailingBuild(boolean[] builds) {
        int lo = 0, hi = builds.length;
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (builds[mid]) hi = mid;
            else lo = mid + 1;
        }
        return lo < builds.length ? lo : -1;
    }
}
