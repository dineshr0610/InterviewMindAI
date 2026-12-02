from itertools import combinations


def highest_normal_form(attributes, fds):
    rules = []
    for fd in fds:
        lhs, rhs = fd.split("->")
        l = frozenset(a for a in lhs.split(",") if a)
        for a in rhs.split(","):
            if a and a not in l:
                rules.append((l, a))       # non-trivial, single attribute on the right
    universe = frozenset(attributes)

    def closure(start):
        c = set(start)
        changed = True
        while changed:
            changed = False
            for l, a in rules:
                if a not in c and l <= c:
                    c.add(a)
                    changed = True
        return c

    keys = []
    for size in range(len(attributes) + 1):
        for comb in combinations(sorted(attributes), size):
            s = frozenset(comb)
            if not any(k <= s for k in keys) and closure(s) >= universe:
                keys.append(s)
    prime = set().union(*keys)
    is_super = lambda x: closure(x) >= universe

    if all(is_super(l) for l, _ in rules):
        return "BCNF"
    if all(is_super(l) or a in prime for l, a in rules):
        return "3NF"
    for k in keys:
        for size in range(len(k)):
            for comb in combinations(sorted(k), size):
                if any(x not in prime for x in closure(comb) - set(comb)):
                    return "1NF"
    return "2NF"
