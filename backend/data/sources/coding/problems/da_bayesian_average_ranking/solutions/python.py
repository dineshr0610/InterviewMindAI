from functools import cmp_to_key


def bayesian_ranking(reviews, prior_mean_tenths, prior_weight):
    stats = {}
    for product, stars in reviews:
        s = stats.setdefault(product, [0, 0])
        s[0] += int(stars)
        s[1] += 1

    def compare(a, b):
        # score * 10 = (C * m10 + 10 * sum) / (C + n); compare the fractions exactly
        na = prior_weight * prior_mean_tenths + 10 * stats[a][0]
        da = prior_weight + stats[a][1]
        nb = prior_weight * prior_mean_tenths + 10 * stats[b][0]
        db = prior_weight + stats[b][1]
        if na * db != nb * da:
            return -1 if na * db > nb * da else 1
        return -1 if a < b else (1 if a > b else 0)

    return sorted(stats, key=cmp_to_key(compare))
