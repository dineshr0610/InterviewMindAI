int most_similar(const std::vector<double>& query, const std::vector<std::vector<double>>& documents) {
    double qn = 0;
    for (double x : query) qn += x * x;
    qn = std::sqrt(qn);
    int best = -1;
    double best_score = -2;
    for (int i = 0; i < (int) documents.size(); i++) {
        double dn = 0, dot = 0;
        for (size_t j = 0; j < query.size(); j++) {
            dn += documents[i][j] * documents[i][j];
            dot += documents[i][j] * query[j];
        }
        dn = std::sqrt(dn);
        if (qn == 0 || dn == 0) continue;
        double score = dot / (qn * dn);
        if (score > best_score + 1e-9) {   // within 1e-9 counts as a tie
            best_score = score;
            best = i;
        }
    }
    return best;
}
