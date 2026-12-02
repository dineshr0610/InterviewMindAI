std::vector<int> cosine_top_k(const std::vector<double>& query, const std::vector<std::vector<double>>& docs, int k) {
    double qn = 0;
    for (double v : query) qn += v * v;
    qn = std::sqrt(qn);
    int n = docs.size();
    std::vector<double> sims;
    for (int i = 0; i < n; i++) {
        double dn = 0, dot = 0;
        for (size_t t = 0; t < query.size(); t++) { dn += docs[i][t] * docs[i][t]; dot += query[t] * docs[i][t]; }
        dn = std::sqrt(dn);
        double sim = qn > 0 && dn > 0 ? dot / (qn * dn) : 0.0;
        sims.push_back(sim);
    }
    std::vector<int> order(n);
    for (int i = 0; i < n; i++) order[i] = i;
    std::sort(order.begin(), order.end(), [&](int a, int b) {
        if (std::fabs(sims[a] - sims[b]) <= 1e-9) return a < b;   // equal within tolerance: smaller index
        return sims[a] > sims[b];
    });
    std::vector<int> out;
    for (int i = 0; i < std::min(k, n); i++) out.push_back(order[i]);
    return out;
}
