import heapq


def migration_order(tables):
    deps = {}
    for spec in tables:
        name, _, refs = spec.partition(":")
        deps[name] = {r for r in refs.split(",") if r}
    for name in deps:
        deps[name] = {r for r in deps[name] if r in deps and r != name}
    users = {name: [] for name in deps}
    indeg = {name: len(refs) for name, refs in deps.items()}
    for name, refs in deps.items():
        for r in refs:
            users[r].append(name)
    ready = [name for name, d in indeg.items() if d == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        t = heapq.heappop(ready)
        order.append(t)
        for u in users[t]:
            indeg[u] -= 1
            if indeg[u] == 0:
                heapq.heappush(ready, u)
    if len(order) == len(deps):
        return order
    # tables on a cycle: strongly connected components with more than one table (Tarjan)
    index, low, stack, on, comp = {}, {}, [], set(), []
    counter = [0]

    def strong(v):
        index[v] = low[v] = counter[0]; counter[0] += 1
        stack.append(v); on.add(v)
        for w in deps[v]:
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            group = []
            while True:
                w = stack.pop(); on.discard(w); group.append(w)
                if w == v:
                    break
            if len(group) > 1:
                comp.extend(group)

    for v in sorted(deps):
        if v not in index:
            strong(v)
    return ["CYCLE"] + sorted(comp)
