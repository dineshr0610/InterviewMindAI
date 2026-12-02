std::vector<std::vector<int>> distinct_arrangements(std::vector<int> nums) {
    std::sort(nums.begin(), nums.end());
    std::vector<std::vector<int>> out;
    do {
        out.push_back(nums);
    } while (std::next_permutation(nums.begin(), nums.end()));
    return out;
}
