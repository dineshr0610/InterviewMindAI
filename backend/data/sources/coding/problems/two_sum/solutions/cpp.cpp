std::vector<int> two_sum(const std::vector<int>& nums, int target) {
    std::unordered_map<long long, int> seen;
    for (int i = 0; i < (int) nums.size(); i++) {
        auto it = seen.find((long long) target - nums[i]);
        if (it != seen.end()) return {it->second, i};
        seen.emplace((long long) nums[i], i);
    }
    return {};
}
