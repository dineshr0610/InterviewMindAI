import heapq


def nearest_points(points, k):
    best = heapq.nsmallest(k, points, key=lambda p: (p[0] * p[0] + p[1] * p[1], p[0], p[1]))
    return [list(p) for p in best]
