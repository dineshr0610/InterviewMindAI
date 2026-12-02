def user_store(retention, ops):
    users = {}  # id -> [email, deleted_at or None]
    out = []
    for op in ops:
        t = int(op[1])
        for uid in [u for u, (_e, d) in users.items() if d is not None and t >= d + retention]:
            del users[uid]

        def email_active(email):
            return any(d is None and e.lower() == email.lower() for e, d in users.values())

        kind = op[0]
        if kind == "create":
            uid, email = op[2], op[3]
            if uid in users:
                out.append("409 id exists")
            elif email_active(email):
                out.append("409 email taken")
            else:
                users[uid] = [email, None]
                out.append("201")
        elif kind == "get":
            u = users.get(op[2])
            out.append(u[0] if u and u[1] is None else "404")
        elif kind == "delete":
            u = users.get(op[2])
            if u and u[1] is None:
                u[1] = t
                out.append("204")
            else:
                out.append("404")
        elif kind == "restore":
            u = users.get(op[2])
            if not u or u[1] is None:
                out.append("404")
            elif email_active(u[0]):
                out.append("409 email taken")
            else:
                u[1] = None
                out.append("200")
        else:
            out.append(",".join(sorted((u for u, (_e, d) in users.items() if d is None), key=lambda s: s.encode())))
    return out
