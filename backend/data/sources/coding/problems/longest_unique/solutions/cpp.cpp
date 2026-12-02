int length_of_longest_substring(const std::string& s) {
    std::vector<int> last(256, -1);
    int start = 0, best = 0;
    for (int i = 0; i < (int) s.size(); i++) {
        unsigned char c = (unsigned char) s[i];
        if (last[c] >= start) start = last[c] + 1;
        last[c] = i;
        best = std::max(best, i - start + 1);
    }
    return best;
}
