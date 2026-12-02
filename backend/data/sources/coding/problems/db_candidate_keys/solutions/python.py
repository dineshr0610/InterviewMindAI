from itertools import combinations


def candidate_keys(attributes, fds):
    rules = []
    for fd in fds:
        lhs, rhs = fd.split("->")
        rules.append((frozenset(a for a in lhs.split(",") if a), frozenset(a for a in rhs.split(",") if a)))
    universe = set(attributes)

    def closure(start):
        c = set(start)
        changed = True
        while changed:
            changed = False
            for l, r in rules:
                if l <= c and not r <= c:
                    c |= r
                    changed = True
        return c

    on_right = set().union(*[r - l for l, r in rules]) if rules else set()
    on_left = set().union(*[l for l, _ in rules]) if rules else set()
    core = sorted(universe - on_right)                       # in every key
    middle = sorted((universe & on_right) & on_left)          # may be in a key
    keys = []
    for size in range(len(middle) + 1):
        for extra in combinations(middle, size):
            cand = set(core) | set(extra)
            if any(k <= cand for k in keys):
                continue
            if closure(cand) >= universe:
                keys.append(frozenset(cand))
    out = [",".join(sorted(k)) for k in keys]
    return sorted(out, key=lambda s: (s.count(",") + 1, s))
