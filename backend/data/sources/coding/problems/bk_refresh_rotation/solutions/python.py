def refresh_server(ttl, max_life, grace, ops):
    tokens = {}    # name -> dict(family, issued, rotated, successor)
    families = {}  # id -> dict(user, start, current, revoked)
    counter = [0]
    out = []

    def issue(fam, t):
        counter[0] += 1
        name = "r%d" % counter[0]
        tokens[name] = {"family": fam, "issued": t, "rotated": None, "successor": None}
        families[fam]["current"] = name
        return name

    for op in ops:
        kind, t = op[0], int(op[1])
        if kind == "login":
            fam = len(families)
            families[fam] = {"user": op[2], "start": t, "current": None, "revoked": False}
            out.append(issue(fam, t))
        elif kind == "refresh":
            tok = tokens.get(op[2])
            if tok is None or families[tok["family"]]["revoked"]:
                out.append("invalid")
                continue
            fam = families[tok["family"]]
            if tok["rotated"] is not None:
                succ = tokens[tok["successor"]]
                if t - tok["rotated"] <= grace and succ["rotated"] is None:
                    out.append(tok["successor"])
                else:
                    fam["revoked"] = True
                    out.append("reuse detected")
                continue
            if t >= tok["issued"] + ttl or t >= fam["start"] + max_life:
                out.append("expired")
                continue
            tok["rotated"] = t
            name = issue(tok["family"], t)
            tok["successor"] = name
            out.append(name)
        elif kind == "logout":
            tok = tokens.get(op[2])
            if tok is None:
                out.append("invalid")
                continue
            fam = families[tok["family"]]
            if fam["revoked"] or fam["current"] != op[2]:
                out.append("invalid")
            else:
                fam["revoked"] = True
                out.append("ok")
        else:
            n = 0
            for fam in families.values():
                if fam["user"] == op[2] and not fam["revoked"]:
                    cur = tokens[fam["current"]]
                    if t < cur["issued"] + ttl and t < fam["start"] + max_life:
                        n += 1
            out.append(str(n))
    return out
