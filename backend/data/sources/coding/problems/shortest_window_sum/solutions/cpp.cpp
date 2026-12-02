int shortest_window_sum(const std::vector<int>& nums, int target) {
    // Prefix sums are strictly increasing, so binary search the latest valid start for each end.
    std::vector<long long> prefix(nums.size() + 1, 0);
    for (size_t i = 0; i < nums.size(); i++) prefix[i + 1] = prefix[i] + nums[i];
    int best = 0;
    for (size_t end = 1; end <= nums.size(); end++) {
        long long need = prefix[end] - target;
        if (need < 0) continue;
        auto it = std::upper_bound(prefix.begin(), prefix.begin() + end, need);
        int start = (int) (it - prefix.begin()) - 1;
        int len = (int) end - start;
        if (best == 0 || len < best) best = len;
    }
    return best;
}
