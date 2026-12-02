def is_armstrong_number(number: int) -> bool:
    digits = str(number)
    power = len(digits)
    return sum(int(d) ** power for d in digits) == number
