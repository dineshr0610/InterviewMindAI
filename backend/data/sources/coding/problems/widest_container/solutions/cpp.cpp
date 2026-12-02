int widest_container(const std::vector<int>& heights) {
    int lo = 0, hi = (int) heights.size() - 1, best = 0;
    while (lo < hi) {
        best = std::max(best, (hi - lo) * std::min(heights[lo], heights[hi]));
        if (heights[lo] < heights[hi]) lo++; else hi--;
    }
    return best;
}
