std::vector<int> rebase(int input_base, const std::vector<int>& digits, int output_base) {
    long long value = 0;
    for (int d : digits) value = value * input_base + d;
    if (value == 0) return {0};
    std::vector<int> out;
    while (value > 0) {
        out.push_back((int) (value % output_base));
        value /= output_base;
    }
    std::reverse(out.begin(), out.end());
    return out;
}
