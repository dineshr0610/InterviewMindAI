def first_failing_build(builds):
    lo, hi = 0, len(builds)
    while lo < hi:
        mid = (lo + hi) // 2
        if builds[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo if lo < len(builds) else -1
