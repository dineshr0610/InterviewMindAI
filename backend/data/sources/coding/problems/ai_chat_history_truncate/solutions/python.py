def truncate_history(roles, contents, budget, overhead):
    cost = [len(c.split()) + overhead for c in contents]
    system = [i for i, r in enumerate(roles) if r == "system"]
    others = [i for i, r in enumerate(roles) if r != "system"]
    total = sum(cost[i] for i in system)
    kept = []
    if others:
        last = others[-1]
        total += cost[last]
        kept.append(last)
    if total > budget:
        return []
    for i in reversed(others[:-1]):
        if total + cost[i] > budget:
            break
        total += cost[i]
        kept.append(i)
    kept.reverse()
    while len(kept) > 1 and roles[kept[0]] == "tool":
        kept.pop(0)
    return sorted(system + kept)
