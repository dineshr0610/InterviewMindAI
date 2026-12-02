def lowest_common_ancestor(nodes, a, b):
    vals = [nodes[0]]
    parent_of = [-1]
    depth = [0]
    parent, i = 0, 1
    while i < len(nodes):
        for _ in range(2):
            if i < len(nodes) and nodes[i] != -1:
                vals.append(nodes[i])
                parent_of.append(parent)
                depth.append(depth[parent] + 1)
            i += 1
        parent += 1
    index = {v: k for k, v in enumerate(vals)}
    x, y = index[a], index[b]
    while depth[x] > depth[y]:
        x = parent_of[x]
    while depth[y] > depth[x]:
        y = parent_of[y]
    while x != y:
        x, y = parent_of[x], parent_of[y]
    return vals[x]
