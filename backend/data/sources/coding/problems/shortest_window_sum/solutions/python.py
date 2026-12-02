def shortest_window_sum(nums, target):
    best = len(nums) + 1
    total = 0
    start = 0
    for end, value in enumerate(nums):
        total += value
        while total >= target:
            best = min(best, end - start + 1)
            total -= nums[start]
            start += 1
    return best if best <= len(nums) else 0
