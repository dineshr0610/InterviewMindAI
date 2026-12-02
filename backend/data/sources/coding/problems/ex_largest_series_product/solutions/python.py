def largest_product(digits: str, span: int) -> int:
    best = 0
    for start in range(len(digits) - span + 1):
        product = 1
        for ch in digits[start:start + span]:
            product *= ord(ch) - ord("0")
        best = max(best, product)
    return best
