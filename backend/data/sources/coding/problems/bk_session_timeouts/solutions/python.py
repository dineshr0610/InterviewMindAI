def session_store(idle, absolute, max_per_user, ops):
    sessions = {}   # sid -> [user, login, last, ended]
    by_user = {}
    out = []
    n = 0

    def alive(s, t):
        return not s[3] and t < s[1] + absolute and t < s[2] + idle

    for op in ops:
        kind, t, arg = op[0], int(op[1]), op[2]
        if kind == "login":
            n += 1
            sid = "s%d" % n
            sessions[sid] = [arg, t, t, False]
            by_user.setdefault(arg, []).append(sid)
            live = [x for x in by_user[arg] if alive(sessions[x], t)]
            if len(live) > max_per_user:
                sessions[live[0]][3] = True
                out.append("%s evicted %s" % (sid, live[0]))
            else:
                out.append(sid)
        elif kind == "request":
            s = sessions.get(arg)
            if s is None or s[3]:
                out.append("unknown")
            elif t >= s[1] + absolute:
                s[3] = True
                out.append("expired absolute")
            elif t >= s[2] + idle:
                s[3] = True
                out.append("expired idle")
            else:
                s[2] = t
                out.append("ok")
        elif kind == "logout":
            s = sessions.get(arg)
            if s is not None and alive(s, t):
                s[3] = True
                out.append("ok")
            else:
                if s is not None:
                    s[3] = True
                out.append("unknown")
        else:
            c = 0
            for sid in by_user.get(arg, []):
                s = sessions[sid]
                if alive(s, t):
                    c += 1
                s[3] = True
            out.append("ended %d" % c)
    return out
