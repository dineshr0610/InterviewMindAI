def luhn_valid(value: str) -> bool:
    total = 0
    count = 0
    for ch in reversed(value):
        if ch == " ":
            continue
        if not ("0" <= ch <= "9"):
            return False
        digit = ord(ch) - ord("0")
        if count % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
        count += 1
    return count > 1 and total % 10 == 0
