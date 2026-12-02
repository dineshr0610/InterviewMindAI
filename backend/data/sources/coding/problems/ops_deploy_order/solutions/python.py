import heapq


def deploy_order(services, deps):
    known = set(services)
    missing = sorted({name for row in deps for name in row if name not in known})
    if missing:
        return ["MISSING"] + missing
    dependents = {s: set() for s in services}
    indegree = {s: 0 for s in services}
    for service, dependency in deps:
        if service not in dependents[dependency]:
            dependents[dependency].add(service)
            indegree[service] += 1
    ready = [s for s in services if indegree[s] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        s = heapq.heappop(ready)
        order.append(s)
        for t in dependents[s]:
            indegree[t] -= 1
            if indegree[t] == 0:
                heapq.heappush(ready, t)
    if len(order) == len(services):
        return order
    on_cycle = []
    for s in services:                      # s is on a cycle iff it can reach itself
        seen, stack = set(), list(dependents[s])
        while stack:
            x = stack.pop()
            if x == s:
                on_cycle.append(s)
                break
            if x not in seen:
                seen.add(x)
                stack.extend(dependents[x])
    return ["CYCLE"] + sorted(on_cycle)
