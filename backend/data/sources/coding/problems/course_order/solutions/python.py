import heapq


def course_order(n, prerequisites):
    after = [[] for _ in range(n)]
    indegree = [0] * n
    for course, required in prerequisites:
        after[required].append(course)
        indegree[course] += 1
    ready = [c for c in range(n) if indegree[c] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        c = heapq.heappop(ready)
        order.append(c)
        for nxt in after[c]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(ready, nxt)
    return order if len(order) == n else []
