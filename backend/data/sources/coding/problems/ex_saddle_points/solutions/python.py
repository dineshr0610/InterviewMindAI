def saddle_points(matrix):
    if not matrix or not matrix[0]:
        return []
    row_max = [max(r) for r in matrix]
    col_min = [min(col) for col in zip(*matrix)]
    return [[i + 1, j + 1] for i, r in enumerate(matrix) for j, v in enumerate(r)
            if v == row_max[i] and v == col_min[j]]
