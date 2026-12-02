std::vector<double> precision_recall(const std::vector<int>& y_true, const std::vector<int>& y_pred) {
    int tp = 0, fp = 0, fn = 0;
    for (size_t i = 0; i < y_true.size(); i++) {
        if (y_true[i] == 1 && y_pred[i] == 1) tp++;
        else if (y_true[i] == 0 && y_pred[i] == 1) fp++;
        else if (y_true[i] == 1 && y_pred[i] == 0) fn++;
    }
    double p = tp + fp > 0 ? (double) tp / (tp + fp) : 0.0;
    double r = tp + fn > 0 ? (double) tp / (tp + fn) : 0.0;
    return {std::round(p * 1000) / 1000.0, std::round(r * 1000) / 1000.0};
}
