std::vector<int> bit_counts(int n) {
    std::vector<int> counts;
    for (int i = 0; i <= n; i++) {
        int c = 0;
        for (unsigned x = (unsigned) i; x; x &= x - 1) c++;
        counts.push_back(c);
    }
    return counts;
}
