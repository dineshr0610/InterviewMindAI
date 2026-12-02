std::vector<std::vector<double>> tfidf_weights(const std::vector<std::string>& docs) {
    int n = docs.size();
    std::vector<std::map<std::string, int>> counts(n);
    std::vector<int> lengths(n, 0);
    std::map<std::string, int> df;
    for (int i = 0; i < n; i++) {
        std::string cur;
        auto flush = [&]() { if (!cur.empty()) { counts[i][cur]++; lengths[i]++; cur.clear(); } };
        for (char ch : docs[i]) {
            char c = (char) std::tolower((unsigned char) ch);
            if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) cur.push_back(c);
            else flush();
        }
        flush();
        for (const auto& kv : counts[i]) df[kv.first]++;
    }
    std::vector<std::vector<double>> out(n);
    for (const auto& kv : df) {
        double idf = std::log((1.0 + n) / (1.0 + kv.second)) + 1;
        for (int i = 0; i < n; i++) {
            double w = 0.0;
            if (lengths[i] > 0) {
                auto it = counts[i].find(kv.first);
                if (it != counts[i].end()) w = (double) it->second / lengths[i] * idf;
            }
            out[i].push_back(w);
        }
    }
    return out;
}
