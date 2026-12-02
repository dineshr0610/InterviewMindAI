def fewest_coins(coins: list[int], target: int) -> list[int]:
    INF = float("inf")
    best = [0] + [INF] * target
    last = [0] * (target + 1)
    for amount in range(1, target + 1):
        for c in coins:
            if c <= amount and best[amount - c] + 1 < best[amount]:
                best[amount] = best[amount - c] + 1
                last[amount] = c
    result = []
    while target > 0:
        result.append(last[target])
        target -= last[target]
    return sorted(result)
