import heapq


def _ver(text):
    parts = [int(p) for p in text.strip().split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def _predicate(spec):
    spec = spec.strip()
    if spec == "*":
        return lambda v: True
    checks = []
    for clause in spec.split(","):
        c = clause.strip()
        if c.startswith(">="):
            lo = _ver(c[2:])
            checks.append(lambda v, lo=lo: v >= lo)
        elif c.startswith("<"):
            hi = _ver(c[1:])
            checks.append(lambda v, hi=hi: v < hi)
        elif c.startswith("=="):
            eq = _ver(c[2:])
            checks.append(lambda v, eq=eq: v == eq)
        elif c.startswith("^"):
            x, y, z = _ver(c[1:])
            hi = (x + 1, 0, 0) if x > 0 else ((0, y + 1, 0) if y > 0 else (0, 0, z + 1))
            checks.append(lambda v, lo=(x, y, z), hi=hi: lo <= v < hi)
        else:
            raise ValueError(c)
    return lambda v: all(check(v) for check in checks)


def resolve(index, requirements):
    def solve(chosen, specs):
        pending = sorted(n for n in specs if n not in chosen)
        if not pending:
            return chosen
        name = pending[0]
        versions = sorted(index.get(name, {}), key=_ver, reverse=True)
        for version in versions:
            v = _ver(version)
            if not all(p(v) for p in specs[name]):
                continue
            deps = index[name][version]
            ok = True
            new_specs = {k: list(vs) for k, vs in specs.items()}
            for dep, spec in deps.items():
                pred = _predicate(spec)
                if dep in chosen and not pred(_ver(chosen[dep])):
                    ok = False
                    break
                if dep == name and not pred(v):
                    ok = False
                    break
                new_specs.setdefault(dep, []).append(pred)
            if not ok:
                continue
            result = solve({**chosen, name: version}, new_specs)
            if result is not None:
                return result
        return None

    start = {name: [_predicate(spec)] for name, spec in requirements.items()}
    chosen = solve({}, start)
    if chosen is None:
        return ["conflict"]
    deps_of = {name: [d for d in index[name][ver] if d in chosen] for name, ver in chosen.items()}
    remaining = {name: len(set(ds)) for name, ds in deps_of.items()}
    users = {name: [] for name in chosen}
    for name, ds in deps_of.items():
        for d in set(ds):
            users[d].append(name)
    ready = [name for name, count in remaining.items() if count == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        name = heapq.heappop(ready)
        order.append(f"{name}=={chosen[name]}")
        for user in users[name]:
            remaining[user] -= 1
            if remaining[user] == 0:
                heapq.heappush(ready, user)
    return order
