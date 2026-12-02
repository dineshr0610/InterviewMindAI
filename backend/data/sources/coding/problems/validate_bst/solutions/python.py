def is_valid_bst(nodes):
    if not nodes or nodes[0] == -1:
        return True
    lo = [None]  # exclusive bounds for each real node, in level order
    hi = [None]
    vals = [nodes[0]]
    parent, i = 0, 1
    while i < len(nodes):
        for side in range(2):
            if i < len(nodes) and nodes[i] != -1:
                v = nodes[i]
                p = vals[parent]
                if side == 0:
                    lo.append(lo[parent]); hi.append(p)
                else:
                    lo.append(p); hi.append(hi[parent])
                vals.append(v)
            i += 1
        parent += 1
    for v, a, b in zip(vals, lo, hi):
        if (a is not None and v <= a) or (b is not None and v >= b):
            return False
    return True
