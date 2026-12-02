std::vector<int> merge_sorted_lists(const std::vector<std::vector<int>>& lists) {
    using Item = std::pair<int, std::pair<int, int>>;
    std::priority_queue<Item, std::vector<Item>, std::greater<Item>> heap;
    for (int i = 0; i < (int) lists.size(); i++) if (!lists[i].empty()) heap.push({lists[i][0], {i, 0}});
    std::vector<int> out;
    while (!heap.empty()) {
        Item top = heap.top();
        heap.pop();
        out.push_back(top.first);
        int i = top.second.first, j = top.second.second + 1;
        if (j < (int) lists[i].size()) heap.push({lists[i][j], {i, j}});
    }
    return out;
}
