std::vector<std::vector<int>> one_hot_encode(const std::vector<std::string>& values,
                                             const std::vector<std::string>& categories) {
    std::unordered_map<std::string, int> index;
    for (int i = 0; i < (int) categories.size(); i++) index[categories[i]] = i;
    std::vector<std::vector<int>> out(values.size(), std::vector<int>(categories.size(), 0));
    for (size_t i = 0; i < values.size(); i++) {
        auto it = index.find(values[i]);
        if (it != index.end()) out[i][it->second] = 1;
    }
    return out;
}
