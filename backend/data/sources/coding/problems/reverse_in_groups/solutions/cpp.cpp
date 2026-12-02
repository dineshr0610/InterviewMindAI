std::vector<int> reverse_in_groups(const std::vector<int>& values, int k) {
    // Linked-list style: rebuild by detaching full groups of k nodes and prepending each node.
    struct Node { int val; Node* next; };
    std::vector<Node> pool(values.size());
    Node* head = nullptr;
    for (int i = (int) values.size() - 1; i >= 0; i--) { pool[i] = {values[i], head}; head = &pool[i]; }
    Node dummy{0, head};
    Node* tail = &dummy;
    while (true) {
        Node* probe = tail->next;
        int count = 0;
        while (probe && count < k) { probe = probe->next; count++; }
        if (count < k) break;
        Node* prev = probe;
        Node* cur = tail->next;
        Node* first = cur;
        for (int i = 0; i < k; i++) { Node* nx = cur->next; cur->next = prev; prev = cur; cur = nx; }
        tail->next = prev;
        tail = first;
    }
    std::vector<int> out;
    for (Node* n = dummy.next; n; n = n->next) out.push_back(n->val);
    return out;
}
