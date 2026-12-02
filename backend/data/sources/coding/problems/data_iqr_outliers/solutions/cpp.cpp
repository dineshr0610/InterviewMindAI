static double iqr_quantile(const std::vector<double>& s, double q) {
    int n = s.size();
    double pos = (n - 1) * q;
    int lo = (int) std::floor(pos);
    if (lo + 1 >= n) return s[lo];
    return s[lo] + (s[lo + 1] - s[lo]) * (pos - lo);
}

std::vector<int> iqr_outliers(const std::vector<double>& values) {
    std::vector<double> s = values;
    std::sort(s.begin(), s.end());
    double q1 = iqr_quantile(s, 0.25), q3 = iqr_quantile(s, 0.75), iqr = q3 - q1;
    double low = q1 - 1.5 * iqr, high = q3 + 1.5 * iqr;
    std::vector<int> out;
    for (int i = 0; i < (int) values.size(); i++) if (values[i] < low || values[i] > high) out.push_back(i);
    return out;
}
