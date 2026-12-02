import heapq
import re


def conflict_serial_order(schedule):
    readers, writers = {}, {}
    edges = {}
    txns = set()
    for op in schedule:
        m = re.fullmatch(r"([RW])(\d+)\((\w+)\)", op)
        kind, t, item = m.group(1), int(m.group(2)), m.group(3)
        txns.add(t)
        edges.setdefault(t, set())
        earlier = set(writers.get(item, ()))
        if kind == "W":
            earlier |= readers.get(item, set())
        for u in earlier:
            if u != t:
                edges.setdefault(u, set()).add(t)
        (writers if kind == "W" else readers).setdefault(item, set()).add(t)
    indeg = {t: 0 for t in txns}
    for u in edges:
        for v in edges[u]:
            indeg[v] += 1
    ready = [t for t in txns if indeg[t] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        t = heapq.heappop(ready)
        order.append(t)
        for v in edges.get(t, ()):
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(ready, v)
    return order if len(order) == len(txns) else []
