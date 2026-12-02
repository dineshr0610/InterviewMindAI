std::vector<int> course_order(int n, const std::vector<std::vector<int>>& prerequisites) {
    std::vector<std::vector<int>> after(n);
    std::vector<int> indegree(n, 0);
    for (const auto& p : prerequisites) {
        after[p[1]].push_back(p[0]);
        indegree[p[0]]++;
    }
    std::priority_queue<int, std::vector<int>, std::greater<int>> ready;
    for (int c = 0; c < n; c++) if (indegree[c] == 0) ready.push(c);
    std::vector<int> order;
    while (!ready.empty()) {
        int c = ready.top();
        ready.pop();
        order.push_back(c);
        for (int nxt : after[c]) if (--indegree[nxt] == 0) ready.push(nxt);
    }
    if ((int) order.size() != n) return {};
    return order;
}
