int search_rotated(const std::vector<int>& nums, int target) {
    int n = (int) nums.size();
    if (n == 0) return -1;
    // Find the rotation point (index of the minimum), then binary search the right half.
    int lo = 0, hi = n - 1;
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (nums[mid] > nums[hi]) lo = mid + 1; else hi = mid;
    }
    int shift = lo;
    lo = 0;
    hi = n - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        int real = (mid + shift) % n;
        if (nums[real] == target) return real;
        if (nums[real] < target) lo = mid + 1; else hi = mid - 1;
    }
    return -1;
}
