def pascals_triangle(count: int) -> list[list[int]]:
    rows = []
    for i in range(count):
        row = [1] * (i + 1)
        for j in range(1, i):
            row[j] = rows[-1][j - 1] + rows[-1][j]
        rows.append(row)
    return rows
