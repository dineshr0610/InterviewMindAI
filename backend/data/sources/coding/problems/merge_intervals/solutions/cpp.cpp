std::vector<std::vector<int>> merge_intervals(std::vector<std::vector<int>> intervals) {
    std::sort(intervals.begin(), intervals.end());
    std::vector<std::vector<int>> merged;
    for (const auto& iv : intervals) {
        if (!merged.empty() && iv[0] <= merged.back()[1]) {
            merged.back()[1] = std::max(merged.back()[1], iv[1]);
        } else {
            merged.push_back({iv[0], iv[1]});
        }
    }
    return merged;
}
