from collections import deque


def _weak(pw, user, min_len):
    checks = [
        ("length", len(pw) >= min_len),
        ("lower", any("a" <= c <= "z" for c in pw)),
        ("upper", any("A" <= c <= "Z" for c in pw)),
        ("digit", any("0" <= c <= "9" for c in pw)),
        ("symbol", any(not (c.isascii() and c.isalnum()) for c in pw)),
        ("username", user.lower() not in pw.lower()),
    ]
    for name, ok in checks:
        if not ok:
            return name
    return None


def auth_events(min_len, max_failures, window, lockout, events):
    users = {}
    out = []
    for ev in events:
        kind, t, user, pw = ev[0], int(ev[1]), ev[2], ev[3]
        if kind == "register":
            if user in users:
                out.append("exists")
                continue
            rule = _weak(pw, user, min_len)
            if rule:
                out.append("weak " + rule)
            else:
                users[user] = {"pw": pw, "fails": deque(), "until": None}
                out.append("created")
            continue
        u = users.get(user)
        if u is None:
            out.append("invalid")
            continue
        if u["until"] is not None:
            if t < u["until"]:
                out.append("locked")
                continue
            u["until"] = None
            u["fails"].clear()
        if pw == u["pw"]:
            u["fails"].clear()
            out.append("ok")
            continue
        f = u["fails"]
        f.append(t)
        while f and f[0] <= t - window:
            f.popleft()
        if len(f) >= max_failures:
            u["until"] = t + lockout
            out.append("locked")
        else:
            out.append("invalid")
    return out
