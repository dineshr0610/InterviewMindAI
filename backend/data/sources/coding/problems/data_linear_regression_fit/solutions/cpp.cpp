std::vector<double> linear_regression_fit(const std::vector<double>& xs, const std::vector<double>& ys) {
    size_t n = xs.size();
    double mx = 0, my = 0;
    for (size_t i = 0; i < n; i++) { mx += xs[i]; my += ys[i]; }
    mx /= n;
    my /= n;
    double sxx = 0, sxy = 0;
    for (size_t i = 0; i < n; i++) {
        sxx += (xs[i] - mx) * (xs[i] - mx);
        sxy += (xs[i] - mx) * (ys[i] - my);
    }
    bool constant = true;
    for (size_t i = 1; i < n; i++) if (xs[i] != xs[0]) { constant = false; break; }
    if (constant) return {0.0, my};
    double slope = sxy / sxx;
    return {slope, my - slope * mx};
}
