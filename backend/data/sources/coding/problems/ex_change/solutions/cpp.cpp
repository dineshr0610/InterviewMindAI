std::vector<int> fewest_coins(const std::vector<int>& coins, int target) {
    const int INF = 1 << 30;
    std::vector<int> best(target + 1, INF), last(target + 1, 0);
    best[0] = 0;
    for (int amount = 1; amount <= target; amount++) {
        for (int c : coins) {
            if (c <= amount && best[amount - c] + 1 < best[amount]) {
                best[amount] = best[amount - c] + 1;
                last[amount] = c;
            }
        }
    }
    std::vector<int> result;
    for (int a = target; a > 0; a -= last[a]) result.push_back(last[a]);
    std::sort(result.begin(), result.end());
    return result;
}
