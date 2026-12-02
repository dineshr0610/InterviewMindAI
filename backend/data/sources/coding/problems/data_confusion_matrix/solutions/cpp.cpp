std::vector<std::vector<int>> confusion_matrix(const std::vector<std::string>& y_true,
                                               const std::vector<std::string>& y_pred,
                                               const std::vector<std::string>& classes) {
    std::unordered_map<std::string, int> index;
    for (int i = 0; i < (int) classes.size(); i++) index[classes[i]] = i;
    int k = classes.size();
    std::vector<std::vector<int>> m(k, std::vector<int>(k, 0));
    for (size_t i = 0; i < y_true.size(); i++) {
        auto a = index.find(y_true[i]);
        auto b = index.find(y_pred[i]);
        if (a != index.end() && b != index.end()) m[a->second][b->second]++;
    }
    return m;
}
