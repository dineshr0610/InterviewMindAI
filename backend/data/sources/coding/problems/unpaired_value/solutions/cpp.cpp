int unpaired_value(const std::vector<int>& nums) {
    std::unordered_map<int, int> count;
    for (int x : nums) count[x]++;
    for (const auto& kv : count) if (kv.second % 2 == 1) return kv.first;
    return 0;
}
