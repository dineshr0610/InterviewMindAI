from collections import deque


def measure(bucket_one, bucket_two, goal, start_bucket):
    cap = (bucket_one, bucket_two)
    s = 0 if start_bucket == "one" else 1
    start = (bucket_one, 0) if s == 0 else (0, bucket_two)

    def forbidden(st):
        return st[s] == 0 and st[1 - s] == cap[1 - s]

    dist = {start: 1}
    q = deque([start])
    while q:
        a, b = q.popleft()
        d = dist[(a, b)]
        if a == goal:
            return [d, 1, b]
        if b == goal:
            return [d, 2, a]
        p12 = min(a, bucket_two - b)
        p21 = min(b, bucket_one - a)
        for nxt in ((bucket_one, b), (a, bucket_two), (0, b), (a, 0), (a - p12, b + p12), (a + p21, b - p21)):
            if nxt not in dist and not forbidden(nxt):
                dist[nxt] = d + 1
                q.append(nxt)
    return []
