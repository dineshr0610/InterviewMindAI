double macro_f1(const std::vector<int>& y_true, const std::vector<int>& y_pred) {
    std::map<int, int> tp, fp, fn;
    std::set<int> labels;
    for (size_t i = 0; i < y_true.size(); i++) {
        labels.insert(y_true[i]);
        labels.insert(y_pred[i]);
        if (y_true[i] == y_pred[i]) tp[y_true[i]]++;
        else { fp[y_pred[i]]++; fn[y_true[i]]++; }
    }
    double total = 0;
    for (int c : labels) {
        int a = tp[c], b = fp[c], d = fn[c];
        double p = a + b ? (double) a / (a + b) : 0;
        double r = a + d ? (double) a / (a + d) : 0;
        total += p + r > 0 ? 2 * p * r / (p + r) : 0;
    }
    return total / labels.size();
}
