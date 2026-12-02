def count_inversions(nums):
    arr = list(nums)
    buf = [0] * len(arr)
    total = 0
    width = 1
    n = len(arr)
    while width < n:
        for lo in range(0, n - width, 2 * width):
            mid, hi = lo + width, min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if arr[i] <= arr[j]:
                    buf[k] = arr[i]; i += 1
                else:
                    buf[k] = arr[j]; j += 1
                    total += mid - i
                k += 1
            buf[k:k + mid - i] = arr[i:mid]
            k += mid - i
            buf[k:k + hi - j] = arr[j:hi]
            arr[lo:hi] = buf[lo:hi]
        width *= 2
    return total
