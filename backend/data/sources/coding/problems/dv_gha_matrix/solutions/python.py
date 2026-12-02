import itertools


def expand_matrix(matrix):
    keys = [k for k in matrix if k not in ("include", "exclude")]
    combos = []
    if keys:
        for values in itertools.product(*(matrix[k] for k in keys)):
            combos.append(dict(zip(keys, values)))
    for ex in matrix.get("exclude", []):
        combos = [c for c in combos if not all(k in c and c[k] == v for k, v in ex.items())]
    base_count = len(combos)
    originals = [dict(c) for c in combos]
    extra = []
    for inc in matrix.get("include", []):
        matched = False
        for i in range(base_count):
            orig = originals[i]
            if all(orig[k] == v for k, v in inc.items() if k in orig):
                combos[i].update(inc)
                matched = True
        if not matched:
            extra.append(dict(inc))
    result = []
    for c in combos + extra:
        result.append(",".join(f"{k}={_fmt(c[k])}" for k in sorted(c)))
    return result


def _fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)
