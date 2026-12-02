def score(rolls):
    if any(r < 0 or r > 10 for r in rolls):
        return -1
    i, total, n = 0, 0, len(rolls)
    for frame in range(9):
        if i >= n:
            return -1
        if rolls[i] == 10:
            if i + 2 >= n:
                return -1
            total += 10 + rolls[i + 1] + rolls[i + 2]
            i += 1
        else:
            if i + 1 >= n or rolls[i] + rolls[i + 1] > 10:
                return -1
            if rolls[i] + rolls[i + 1] == 10:
                if i + 2 >= n:
                    return -1
                total += 10 + rolls[i + 2]
            else:
                total += rolls[i] + rolls[i + 1]
            i += 2
    rest = rolls[i:]
    if len(rest) < 2:
        return -1
    a, b = rest[0], rest[1]
    if a == 10:
        if len(rest) != 3:
            return -1
        c = rest[2]
        if b != 10 and b + c > 10:
            return -1
        return total + a + b + c
    if a + b > 10:
        return -1
    if a + b == 10:
        if len(rest) != 3:
            return -1
        return total + 10 + rest[2]
    if len(rest) != 2:
        return -1
    return total + a + b
