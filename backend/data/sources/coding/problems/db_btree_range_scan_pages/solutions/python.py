from bisect import bisect_left, bisect_right


def range_scan_pages(keys, leaf_capacity, fanout, queries):
    leaves = max(1, (len(keys) + leaf_capacity - 1) // leaf_capacity)
    height, nodes = 1, leaves
    while nodes > 1:
        nodes = (nodes + fanout - 1) // fanout
        height += 1
    out = []
    for lo, hi in queries:
        first = bisect_left(keys, lo)
        last = bisect_right(keys, hi) - 1
        if first > last:
            leaf_pages = 1
        else:
            leaf_pages = last // leaf_capacity - first // leaf_capacity + 1
        out.append(height - 1 + leaf_pages)
    return out
