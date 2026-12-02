long long count_inversions(const std::vector<int>& nums) {
    // Fenwick tree over value ranks.
    std::vector<int> sorted_vals(nums);
    std::sort(sorted_vals.begin(), sorted_vals.end());
    sorted_vals.erase(std::unique(sorted_vals.begin(), sorted_vals.end()), sorted_vals.end());
    int m = (int) sorted_vals.size();
    std::vector<int> tree(m + 1, 0);
    long long total = 0;
    for (int i = (int) nums.size() - 1; i >= 0; i--) {
        int r = (int) (std::lower_bound(sorted_vals.begin(), sorted_vals.end(), nums[i]) - sorted_vals.begin());
        for (int x = r; x > 0; x -= x & -x) total += tree[x];  // strictly smaller values to the right
        for (int x = r + 1; x <= m; x += x & -x) tree[x]++;
    }
    return total;
}
