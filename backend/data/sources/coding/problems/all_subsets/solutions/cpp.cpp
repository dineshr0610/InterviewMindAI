std::vector<std::vector<int>> all_subsets(std::vector<int> nums) {
    std::sort(nums.begin(), nums.end());
    std::vector<std::vector<int>> out(1);
    for (int v : nums) {
        size_t size = out.size();
        for (size_t i = 0; i < size; i++) {
            std::vector<int> next = out[i];
            next.push_back(v);
            out.push_back(next);
        }
    }
    return out;
}
