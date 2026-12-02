struct LcaNode { int val; LcaNode* left; LcaNode* right; };

static LcaNode* lca_find(LcaNode* node, int a, int b) {
    if (!node || node->val == a || node->val == b) return node;
    LcaNode* l = lca_find(node->left, a, b);
    LcaNode* r = lca_find(node->right, a, b);
    if (l && r) return node;
    return l ? l : r;
}

int lowest_common_ancestor(const std::vector<int>& nodes, int a, int b) {
    std::vector<LcaNode> pool;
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
    return lca_find(&pool[0], a, b)->val;
}
