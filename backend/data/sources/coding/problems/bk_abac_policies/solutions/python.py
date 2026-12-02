def _operand(tok):
    if tok.startswith(("subject.", "resource.", "env.")):
        return ("ref", tok)
    return ("lit", tok)


def _parse(policy):
    pid, effect, actions, rtype, cond = policy.split("|")
    clauses = []
    if cond:
        for c in cond.split(" and "):
            left, op, right = c.split(" ", 2)
            if op == "in":
                clauses.append((_operand(left), op, ("list", right[1:-1].split(","))))
            else:
                clauses.append((_operand(left), op, _operand(right)))
    return pid, effect, set(actions.split(",")), rtype, clauses


def _num(v):
    return v.isdigit() and v.isascii()


def _holds(clause, attrs):
    (lk, lv), op, (rk, rv) = clause
    left = attrs.get(lv) if lk == "ref" else lv
    if left is None:
        return False
    if op == "in":
        return left in rv
    right = attrs.get(rv) if rk == "ref" else rv
    if right is None:
        return False
    if op in ("<", "<=", ">", ">="):
        if not (_num(left) and _num(right)):
            return False
        a, b = int(left), int(right)
        return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
    if _num(left) and _num(right):
        eq = int(left) == int(right)
    else:
        eq = left == right
    return eq if op == "==" else not eq


def decide(policies, requests):
    parsed = [_parse(p) for p in policies]
    out = []
    for action, rtype, attr_text in requests:
        attrs = {}
        for pair in attr_text.split(";"):
            if pair:
                k, _, v = pair.partition("=")
                attrs[k] = v
        permits, denies = [], []
        for pid, effect, actions, ptype, clauses in parsed:
            if ("*" not in actions and action not in actions) or (ptype != "*" and ptype != rtype):
                continue
            if all(_holds(c, attrs) for c in clauses):
                (denies if effect == "deny" else permits).append(pid)
        key = lambda s: s.encode()
        if denies:
            out.append("deny " + ",".join(sorted(denies, key=key)))
        elif permits:
            out.append("permit " + ",".join(sorted(permits, key=key)))
        else:
            out.append("deny default")
    return out
