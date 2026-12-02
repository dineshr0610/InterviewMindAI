double roc_auc(const std::vector<int>& labels, const std::vector<double>& scores) {
    int n = labels.size();
    long long pos = 0;
    for (int y : labels) if (y == 1) pos++;
    long long neg = n - pos;
    if (pos == 0 || neg == 0) return -1.0;
    std::vector<int> order(n);
    for (int i = 0; i < n; i++) order[i] = i;
    std::sort(order.begin(), order.end(), [&](int a, int b) { return scores[a] < scores[b]; });
    double rank_sum = 0;
    for (int i = 0; i < n;) {
        int j = i;
        while (j + 1 < n && scores[order[j + 1]] == scores[order[i]]) j++;
        double avg = (i + j) / 2.0 + 1;
        for (int k = i; k <= j; k++) if (labels[order[k]] == 1) rank_sum += avg;
        i = j + 1;
    }
    return (rank_sum - pos * (pos + 1) / 2.0) / ((double) pos * neg);
}
