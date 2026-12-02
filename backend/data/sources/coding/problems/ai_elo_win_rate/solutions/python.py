import functools


def arena_leaderboard(models, battles, k, initial):
    rating = {m: float(initial) for m in models}
    games = {m: 0 for m in models}
    points = {m: 0.0 for m in models}
    for a, b, outcome in battles:
        if a not in rating or b not in rating or a == b or outcome not in ("a", "b", "tie"):
            continue
        ra, rb = rating[a], rating[b]
        ea = 1 / (1 + 10 ** ((rb - ra) / 400))
        sa = 1.0 if outcome == "a" else 0.0 if outcome == "b" else 0.5
        rating[a] = ra + k * (sa - ea)
        rating[b] = rb + k * ((1 - sa) - (1 - ea))
        games[a] += 1
        games[b] += 1
        points[a] += sa
        points[b] += 1 - sa

    def cmp(x, y):
        if abs(rating[x] - rating[y]) > 1e-9:
            return -1 if rating[x] > rating[y] else 1
        return -1 if x < y else (1 if x > y else 0)

    order = sorted(models, key=functools.cmp_to_key(cmp))
    return [[m, rating[m], points[m] / games[m] if games[m] else 0.0, games[m]] for m in order]
