import heapq
from collections import Counter

def group_kfold(groups, k):
    sizes = Counter(groups)
    if k < 2 or len(sizes) < k:
        return []
    heap = [(0, f) for f in range(k)]
    fold_of = {}
    for g in sorted(sizes, key=lambda g: (-sizes[g], g)):
        load, f = heapq.heappop(heap)
        fold_of[g] = f
        heapq.heappush(heap, (load + sizes[g], f))
    return [fold_of[g] for g in groups]
