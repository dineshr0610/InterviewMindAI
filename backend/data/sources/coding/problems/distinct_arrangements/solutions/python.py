def distinct_arrangements(nums):
    values = sorted(nums)
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    keys = sorted(counts)
    out, current = [], []

    def place():
        if len(current) == len(values):
            out.append(list(current))
            return
        for k in keys:
            if counts[k]:
                counts[k] -= 1
                current.append(k)
                place()
                current.pop()
                counts[k] += 1

    place()
    return out
