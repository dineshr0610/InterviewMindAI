int fewest_coins(const std::vector<int>& coins, int amount) {
    // Breadth-first search over amounts: level = number of coins used.
    std::vector<int> dist(amount + 1, -1);
    std::queue<int> q;
    dist[0] = 0;
    q.push(0);
    while (!q.empty()) {
        int v = q.front();
        q.pop();
        if (v == amount) return dist[v];
        for (int c : coins) {
            long long nv = (long long) v + c;
            if (nv <= amount && dist[nv] < 0) {
                dist[nv] = dist[v] + 1;
                q.push((int) nv);
            }
        }
    }
    return -1;
}
