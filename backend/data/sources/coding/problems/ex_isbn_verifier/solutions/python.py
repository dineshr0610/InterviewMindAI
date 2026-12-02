def is_valid_isbn(isbn: str) -> bool:
    total = 0
    position = 0
    for ch in isbn:
        if ch == "-":
            continue
        if position >= 10:
            return False
        if "0" <= ch <= "9":
            value = ord(ch) - ord("0")
        elif ch == "X" and position == 9:
            value = 10
        else:
            return False
        total += value * (10 - position)
        position += 1
    return position == 10 and total % 11 == 0
