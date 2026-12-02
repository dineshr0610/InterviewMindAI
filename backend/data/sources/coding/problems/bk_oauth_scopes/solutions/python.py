def check_scopes(endpoints, requests):
    table = {}
    for e in endpoints:
        parts = e.split()
        table[parts[0] + " " + parts[1]] = parts[2:]
    out = []
    for route, scopes, state in requests:
        if route not in table:
            out.append("404")
            continue
        if state != "valid":
            out.append("401 invalid_token")
            continue
        granted = set()
        for s in scopes.split():
            granted.add(s)
            res, _, level = s.partition(":")
            if level == "write":
                granted.add(res + ":read")
            elif level == "admin":
                granted.update({res + ":read", res + ":write"})
        if "admin" in granted:
            out.append("200")
            continue
        missing = [s for s in table[route] if s not in granted]
        out.append("403 insufficient_scope " + " ".join(missing) if missing else "200")
    return out
