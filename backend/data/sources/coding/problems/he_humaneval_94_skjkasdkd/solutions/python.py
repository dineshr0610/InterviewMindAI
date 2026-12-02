def largest_prime_digit_sum(lst):
    def is_prime(p):
        if p < 2:
            return False
        d = 2
        while d * d <= p:
            if p % d == 0:
                return False
            d += 1
        return True

    best = 0
    for x in lst:
        if x > best and is_prime(x):
            best = x
    return sum(int(ch) for ch in str(best)) if best else 0
