def attribute_closure(fds, attrs):
    rules = []
    for fd in fds:
        lhs, rhs = fd.split("->")
        rules.append(({a for a in lhs.split(",") if a}, {a for a in rhs.split(",") if a}))
    closure = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in rules:
            if lhs <= closure and not rhs <= closure:
                closure |= rhs
                changed = True
    return sorted(closure)
