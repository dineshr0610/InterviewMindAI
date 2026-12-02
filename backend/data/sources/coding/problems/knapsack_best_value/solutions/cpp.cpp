int knapsack_best_value(const std::vector<int>& weights, const std::vector<int>& values, int capacity) {
    size_t n = weights.size();
    std::vector<std::vector<int>> dp(n + 1, std::vector<int>(capacity + 1, 0));
    for (size_t i = 1; i <= n; i++) {
        for (int c = 0; c <= capacity; c++) {
            dp[i][c] = dp[i - 1][c];
            if (weights[i - 1] <= c) dp[i][c] = std::max(dp[i][c], dp[i - 1][c - weights[i - 1]] + values[i - 1]);
        }
    }
    return dp[n][capacity];
}
