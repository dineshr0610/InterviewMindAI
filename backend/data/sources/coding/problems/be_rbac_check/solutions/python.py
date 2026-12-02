def _matches(pattern, permission):
    if pattern == "*":
        return True
    p_res, p_act = pattern.split(":", 1)
    res, act = permission.split(":", 1)
    return p_res in ("*", res) and p_act in ("*", act)


def check_permissions(policies, user_roles, requests):
    parents, allows, denies = {}, {}, {}
    for role, kind, target in policies:
        bucket = {"inherits": parents, "allow": allows, "deny": denies}[kind]
        bucket.setdefault(role, []).append(target)
    effective, stack = set(), list(user_roles)
    while stack:
        role = stack.pop()
        if role in effective:
            continue
        effective.add(role)
        stack.extend(parents.get(role, []))
    allow = [p for r in effective for p in allows.get(r, [])]
    deny = [p for r in effective for p in denies.get(r, [])]
    return [not any(_matches(p, req) for p in deny) and any(_matches(p, req) for p in allow) for req in requests]
