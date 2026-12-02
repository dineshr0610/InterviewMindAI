std::vector<std::vector<std::string>> latest_per_key(const std::vector<std::vector<std::string>>& rows) {
    std::map<std::string, std::pair<long long, std::string>> best;
    for (const auto& row : rows) {
        long long t = std::stoll(row[1]);
        auto it = best.find(row[0]);
        if (it == best.end() || t > it->second.first) best[row[0]] = {t, row[2]};
    }
    std::vector<std::vector<std::string>> out;
    for (const auto& kv : best) out.push_back({kv.first, kv.second.second});
    return out;
}
