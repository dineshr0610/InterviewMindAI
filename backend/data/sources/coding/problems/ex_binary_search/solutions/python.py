def binary_search(array: list[int], value: int) -> int:
    lo, hi = 0, len(array) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if array[mid] == value:
            return mid
        if array[mid] < value:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
