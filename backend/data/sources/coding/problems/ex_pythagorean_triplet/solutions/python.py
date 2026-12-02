def triplets_with_sum(n):
    out = []
    for a in range(1, n // 3 + 1):
        num = n * n - 2 * n * a
        den = 2 * (n - a)
        if num % den == 0:
            b = num // den
            c = n - a - b
            if a < b < c:
                out.append([a, b, c])
    return out
