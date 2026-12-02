def _contains(big, small):
    if not small:
        return True
    n, m = len(big), len(small)
    for i in range(n - m + 1):
        if big[i:i + m] == small:
            return True
    return False


def sublist(list_one, list_two):
    if list_one == list_two:
        return "equal"
    if len(list_one) < len(list_two) and _contains(list_two, list_one):
        return "sublist"
    if len(list_one) > len(list_two) and _contains(list_one, list_two):
        return "superlist"
    return "unequal"
