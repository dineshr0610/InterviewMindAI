def rebase(input_base: int, digits: list[int], output_base: int) -> list[int]:
    value = 0
    for d in digits:
        value = value * input_base + d
    if value == 0:
        return [0]
    out = []
    while value:
        value, rem = divmod(value, output_base)
        out.append(rem)
    return out[::-1]
