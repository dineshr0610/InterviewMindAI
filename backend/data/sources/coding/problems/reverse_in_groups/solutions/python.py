def reverse_in_groups(values, k):
    out = list(values)
    for start in range(0, len(out) - k + 1, k):
        out[start:start + k] = out[start:start + k][::-1]
    return out
