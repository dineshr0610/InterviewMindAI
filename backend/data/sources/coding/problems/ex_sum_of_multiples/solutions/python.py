def sum_of_multiples(factors: list[int], limit: int) -> int:
    marked = [False] * limit
    for f in factors:
        if f <= 0:
            continue
        for m in range(f, limit, f):
            marked[m] = True
    return sum(i for i in range(limit) if marked[i])
