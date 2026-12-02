struct BstNode { long long val; BstNode* left; BstNode* right; };

static bool bst_ok(BstNode* node, long long lo, long long hi) {
    if (!node) return true;
    if (node->val <= lo || node->val >= hi) return false;
    return bst_ok(node->left, lo, node->val) && bst_ok(node->right, node->val, hi);
}

bool is_valid_bst(const std::vector<int>& nodes) {
    if (nodes.empty() || nodes[0] == -1) return true;
    std::vector<BstNode> pool;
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
    return bst_ok(&pool[0], -1, 2000000000LL);
}
