std::vector<std::string> top_k_frequent(const std::vector<std::string>& words, int k) {
    std::unordered_map<std::string, int> counts;
    for (const auto& w : words) counts[w]++;
    std::vector<std::pair<int, std::string>> items;
    for (const auto& kv : counts) items.push_back({-kv.second, kv.first});
    std::sort(items.begin(), items.end());
    std::vector<std::string> out;
    for (int i = 0; i < k; i++) out.push_back(items[i].second);
    return out;
}
