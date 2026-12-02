def prime_fib(n):
    def is_prime(p):
        if p < 2:
            return False
        d = 2
        while d * d <= p:
            if p % d == 0:
                return False
            d += 1
        return True

    a, b = 0, 1
    while True:
        a, b = b, a + b
        if is_prime(a):
            n -= 1
            if n == 0:
                return a
