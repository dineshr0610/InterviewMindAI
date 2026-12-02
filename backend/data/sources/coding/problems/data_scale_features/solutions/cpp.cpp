std::vector<double> scale_features(const std::vector<double>& values, const std::string& method) {
    size_t n = values.size();
    std::vector<double> out(n, 0.0);
    if (n == 0) return out;
    if (method == "minmax") {
        double lo = *std::min_element(values.begin(), values.end());
        double hi = *std::max_element(values.begin(), values.end());
        if (hi == lo) return out;
        for (size_t i = 0; i < n; i++) out[i] = (values[i] - lo) / (hi - lo);
        return out;
    }
    if (*std::min_element(values.begin(), values.end()) == *std::max_element(values.begin(), values.end())) return out;
    double sum = 0;
    for (double v : values) sum += v;
    double mean = sum / n, sq = 0;
    for (double v : values) sq += (v - mean) * (v - mean);
    double sd = std::sqrt(sq / n);
    for (size_t i = 0; i < n; i++) out[i] = (values[i] - mean) / sd;
    return out;
}
