static long long gcd_ll(long long a, long long b) {
    return b == 0 ? a : gcd_ll(b, a % b);
}

std::vector<long long> gcd_lcm(const std::vector<int>& nums) {
    long long g = 0, l = 1;
    for (int x : nums) {
        g = gcd_ll(g, x);
        l = l / gcd_ll(l, x) * x;
    }
    return {g, l};
}
