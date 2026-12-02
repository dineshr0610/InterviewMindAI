def digits(n):
    product, seen = 1, False
    while n > 0:
        d = n % 10
        if d % 2 == 1:
            product *= d
            seen = True
        n //= 10
    return product if seen else 0
