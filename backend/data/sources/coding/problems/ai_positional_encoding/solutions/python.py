import math


def positional_encoding(positions, d_model):
    inv = [10000 ** (-(2 * (j // 2)) / d_model) for j in range(d_model)]
    rows = []
    for pos in positions:
        rows.append([math.sin(pos * inv[j]) if j % 2 == 0 else math.cos(pos * inv[j]) for j in range(d_model)])
    return rows
