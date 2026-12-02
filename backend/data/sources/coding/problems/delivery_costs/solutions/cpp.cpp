std::vector<long long> delivery_costs(int n, const std::vector<std::vector<int>>& roads, int depot) {
    std::vector<std::vector<std::pair<int, int>>> adj(n);
    for (const auto& r : roads) adj[r[0]].push_back({r[1], r[2]});
    const long long INF = (long long) 4e18;
    std::vector<long long> dist(n, INF);
    using Item = std::pair<long long, int>;
    std::priority_queue<Item, std::vector<Item>, std::greater<Item>> heap;
    dist[depot] = 0;
    heap.push({0, depot});
    while (!heap.empty()) {
        long long d = heap.top().first;
        int u = heap.top().second;
        heap.pop();
        if (d > dist[u]) continue;
        for (const auto& edge : adj[u]) {
            int v = edge.first, w = edge.second;
            if (d + w < dist[v]) {
                dist[v] = d + w;
                heap.push({dist[v], v});
            }
        }
    }
    for (auto& x : dist) if (x == INF) x = -1;
    return dist;
}
