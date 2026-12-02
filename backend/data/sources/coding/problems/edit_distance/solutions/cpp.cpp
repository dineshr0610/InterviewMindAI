int edit_distance(const std::string& source, const std::string& target) {
    size_t n = source.size(), m = target.size();
    std::vector<std::vector<int>> dp(n + 1, std::vector<int>(m + 1, 0));
    for (size_t i = 0; i <= n; i++) dp[i][0] = (int) i;
    for (size_t j = 0; j <= m; j++) dp[0][j] = (int) j;
    for (size_t i = 1; i <= n; i++) {
        for (size_t j = 1; j <= m; j++) {
            int sub = dp[i - 1][j - 1] + (source[i - 1] == target[j - 1] ? 0 : 1);
            dp[i][j] = std::min(sub, std::min(dp[i - 1][j], dp[i][j - 1]) + 1);
        }
    }
    return dp[n][m];
}
