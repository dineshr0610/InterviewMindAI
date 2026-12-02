int count_components(int n, const std::vector<std::vector<int>>& edges) {
    std::vector<std::vector<int>> adj(n);
    for (const auto& e : edges) {
        adj[e[0]].push_back(e[1]);
        adj[e[1]].push_back(e[0]);
    }
    std::vector<char> seen(n, 0);
    int components = 0;
    std::vector<int> stack;
    for (int s = 0; s < n; s++) {
        if (seen[s]) continue;
        components++;
        seen[s] = 1;
        stack.push_back(s);
        while (!stack.empty()) {
            int u = stack.back();
            stack.pop_back();
            for (int v : adj[u]) if (!seen[v]) { seen[v] = 1; stack.push_back(v); }
        }
    }
    return components;
}
