def tree_height(nodes):
    if not nodes or nodes[0] == -1:
        return 0
    depth = [1]  # depth of each real node, in level order
    parent_slot = 0
    i = 1
    best = 1
    while i < len(nodes):
        for _ in range(2):
            if i < len(nodes) and nodes[i] != -1:
                depth.append(depth[parent_slot] + 1)
                best = max(best, depth[-1])
            i += 1
        parent_slot += 1
    return best
