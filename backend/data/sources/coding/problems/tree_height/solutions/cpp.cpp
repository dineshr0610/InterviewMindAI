struct HeightNode { int val; HeightNode* left; HeightNode* right; };

static int height_of(HeightNode* node) {
    if (!node) return 0;
    return 1 + std::max(height_of(node->left), height_of(node->right));
}

int tree_height(const std::vector<int>& nodes) {
    if (nodes.empty() || nodes[0] == -1) return 0;
    std::vector<HeightNode> pool;
    pool.reserve(nodes.size());
    pool.push_back({nodes[0], nullptr, nullptr});
    size_t parent = 0, i = 1;
    while (i < nodes.size() && parent < pool.size()) {
        for (int side = 0; side < 2; side++, i++) {
            if (i < nodes.size() && nodes[i] != -1) {
                pool.push_back({nodes[i], nullptr, nullptr});
                if (side == 0) pool[parent].left = &pool.back(); else pool[parent].right = &pool.back();
            }
        }
        parent++;
    }
    return height_of(&pool[0]);
}
