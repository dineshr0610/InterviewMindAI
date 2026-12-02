def linear_regression_fit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if min(xs) == max(xs):                 # all xs equal: decided exactly, not via a float sxx
        return [0.0, my]
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    return [slope, my - slope * mx]
