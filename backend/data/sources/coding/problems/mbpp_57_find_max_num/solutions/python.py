def find_max_num(arr):
    value = 0
    for d in sorted(arr, reverse=True):
        value = value * 10 + d
    return value
