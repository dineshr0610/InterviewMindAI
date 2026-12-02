std::vector<double> moving_average(const std::vector<double>& values, int k) {
    std::vector<double> out;
    if (k <= 0 || k > (int) values.size()) return out;
    double window = 0;
    for (int i = 0; i < k; i++) window += values[i];
    out.push_back(std::round(window / k * 100) / 100.0);
    for (int i = k; i < (int) values.size(); i++) {
        window += values[i] - values[i - k];
        out.push_back(std::round(window / k * 100) / 100.0);
    }
    return out;
}
