std::vector<long long> prime_factors(long long value) {
    std::vector<long long> factors;
    for (long long d = 2; d * d <= value; d++) {
        while (value % d == 0) {
            factors.push_back(d);
            value /= d;
        }
    }
    if (value > 1) factors.push_back(value);
    return factors;
}
