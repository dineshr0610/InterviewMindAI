def all_subsets(nums):
    values = sorted(nums)
    out = []
    for mask in range(1 << len(values)):
        out.append([values[i] for i in range(len(values)) if mask >> i & 1])
    return out
