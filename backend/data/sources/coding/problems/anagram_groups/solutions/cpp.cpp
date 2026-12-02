std::vector<std::vector<std::string>> anagram_groups(const std::vector<std::string>& words) {
    std::map<std::string, std::vector<std::string>> groups;
    for (const auto& w : words) {
        std::string key = w;
        std::sort(key.begin(), key.end());
        groups[key].push_back(w);
    }
    std::vector<std::vector<std::string>> result;
    for (auto& kv : groups) {
        std::sort(kv.second.begin(), kv.second.end());
        result.push_back(kv.second);
    }
    std::sort(result.begin(), result.end(), [](const std::vector<std::string>& a, const std::vector<std::string>& b) { return a[0] < b[0]; });
    return result;
}
