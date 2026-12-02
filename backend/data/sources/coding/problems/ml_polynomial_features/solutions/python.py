from itertools import combinations, combinations_with_replacement

def polynomial_features(rows, degree, interaction_only, include_bias):
    if not rows:
        return []
    d = len(rows[0])
    gen = combinations if interaction_only else combinations_with_replacement
    terms = [t for k in range(1, degree + 1) for t in gen(range(d), k)]
    out = []
    for row in rows:
        vals = [1.0] if include_bias else []
        for t in terms:
            p = 1.0
            for j in t:
                p *= row[j]
            vals.append(p)
        out.append(vals)
    return out
