import fnmatch
import re

RANGE = re.compile(r"^(.*)\[([0-9]+|[a-z]):([0-9]+|[a-z])(?::([0-9]+))?\](.*)$")


def expand(pattern):
    m = RANGE.match(pattern)
    if not m:
        return [pattern]
    head, a, b, step, tail = m.groups()
    step = int(step) if step else 1
    if a.isdigit() and b.isdigit():
        width = len(a) if a.startswith("0") and len(a) > 1 else 0
        return [head + str(i).zfill(width) + tail for i in range(int(a), int(b) + 1, step)]
    if a.isalpha() and b.isalpha():
        return [head + chr(c) + tail for c in range(ord(a), ord(b) + 1, step)]
    return [pattern]


def select_hosts(inventory, patterns):
    direct = {"all": [], "ungrouped": []}
    children = {}
    hosts = []
    section, kind = "ungrouped", "hosts"
    for raw in inventory.split("\n"):
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1]
            if name.endswith(":children"):
                section, kind = name[:-9], "children"
            elif name.endswith(":vars"):
                section, kind = name[:-5], "vars"
            else:
                section, kind = name, "hosts"
            direct.setdefault(section, [])
            children.setdefault(section, [])
            continue
        token = line.split()[0]
        if kind == "hosts":
            for h in expand(token):
                direct[section].append(h)
                if h not in hosts:
                    hosts.append(h)
        elif kind == "children":
            children.setdefault(section, []).append(token)
            direct.setdefault(token, [])

    def members(group, seen=None):
        seen = seen or set()
        if group in seen:
            return set()
        seen.add(group)
        out = set(direct.get(group, []))
        for c in children.get(group, []):
            out |= members(c, seen)
        return out

    grouped = set()
    for g in direct:
        if g not in ("all", "ungrouped"):
            grouped |= members(g)
    ungrouped = {h for h in hosts if h not in grouped}

    def resolve(term):
        if term in ("all", "*"):
            return set(hosts)
        if term == "ungrouped":
            return set(ungrouped)
        if "*" in term:
            out = {h for h in hosts if fnmatch.fnmatchcase(h, term)}
            for g in direct:
                if g not in ("all", "ungrouped") and fnmatch.fnmatchcase(g, term):
                    out |= members(g)
            return out
        if term in direct and term not in ("all", "ungrouped"):
            return members(term)
        return {term} if term in hosts else set()

    results = []
    for pattern in patterns:
        terms = [t for t in re.split(r"[:,]", pattern) if t]
        union, inter, excl = set(), [], set()
        for t in terms:
            if t.startswith("&"):
                inter.append(resolve(t[1:]))
            elif t.startswith("!"):
                excl |= resolve(t[1:])
            else:
                union |= resolve(t)
        for s in inter:
            union &= s
        results.append(sorted(union - excl))
    return results
