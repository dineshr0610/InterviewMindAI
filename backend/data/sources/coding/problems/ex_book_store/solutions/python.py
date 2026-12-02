from functools import lru_cache

GROUP = {1: 800, 2: 1520, 3: 2160, 4: 2560, 5: 3000}


def total(basket):
    counts = tuple(sorted((basket.count(b) for b in range(1, 6)), reverse=True))

    @lru_cache(maxsize=None)
    def best(state):
        if state[0] == 0:
            return 0
        res = None
        distinct = sum(1 for x in state if x > 0)
        for k in range(1, distinct + 1):
            nxt = list(state)
            for i in range(k):
                nxt[i] -= 1
            cost = GROUP[k] + best(tuple(sorted(nxt, reverse=True)))
            if res is None or cost < res:
                res = cost
        return res

    return best(counts)
