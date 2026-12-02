int first_failing_build(const std::vector<bool>& builds) {
    int lo = 0, hi = (int) builds.size();
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (builds[mid]) hi = mid; else lo = mid + 1;
    }
    return lo < (int) builds.size() ? lo : -1;
}
