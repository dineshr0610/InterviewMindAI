std::vector<std::vector<double>> kmeans_step(const std::vector<std::vector<double>>& points,
                                             const std::vector<std::vector<double>>& centroids) {
    size_t k = centroids.size(), d = centroids[0].size();
    std::vector<std::vector<double>> sums(k, std::vector<double>(d, 0.0));
    std::vector<int> counts(k, 0);
    for (const auto& p : points) {
        size_t best = 0;
        double best_dist = INFINITY;
        for (size_t j = 0; j < k; j++) {
            double dist = 0;
            for (size_t t = 0; t < d; t++) dist += (p[t] - centroids[j][t]) * (p[t] - centroids[j][t]);
            if (dist < best_dist) { best = j; best_dist = dist; }
        }
        counts[best]++;
        for (size_t t = 0; t < d; t++) sums[best][t] += p[t];
    }
    std::vector<std::vector<double>> out = centroids;
    for (size_t j = 0; j < k; j++)
        if (counts[j] > 0)
            for (size_t t = 0; t < d; t++) out[j][t] = sums[j][t] / counts[j];
    return out;
}
