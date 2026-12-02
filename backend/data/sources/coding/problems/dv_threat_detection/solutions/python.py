from collections import Counter, deque


def detect_threats(lines, window, brute_threshold, spray_threshold, scan_threshold):
    fails = {}      # ip -> deque[(t, user)]
    users = {}      # ip -> Counter of users inside the window
    drops = {}      # src -> deque[(t, port)]
    ports = {}      # src -> Counter of ports inside the window
    flagged = {}    # ip -> set of credential-attack types already raised
    scanned = set()
    compromised = set()
    out = []
    for line in lines:
        f = line.split()
        if len(f) != 5 or not f[0].isdigit():
            continue
        t, source = int(f[0]), f[1]
        if source == "sshd" and f[4] in ("fail", "ok"):
            ip, user, result = f[2], f[3], f[4]
            if result == "ok":
                if flagged.get(ip) and (ip, user) not in compromised:
                    compromised.add((ip, user))
                    out.append(f"{t} COMPROMISE {ip} {user}")
                continue
            dq = fails.setdefault(ip, deque())
            cnt = users.setdefault(ip, Counter())
            dq.append((t, user))
            cnt[user] += 1
            while dq[0][0] < t - window:
                _, old = dq.popleft()
                cnt[old] -= 1
                if cnt[old] == 0:
                    del cnt[old]
            raised = flagged.setdefault(ip, set())
            if len(dq) >= brute_threshold and "BRUTE_FORCE" not in raised:
                raised.add("BRUTE_FORCE")
                out.append(f"{t} BRUTE_FORCE {ip}")
            if len(cnt) >= spray_threshold and "PASSWORD_SPRAY" not in raised:
                raised.add("PASSWORD_SPRAY")
                out.append(f"{t} PASSWORD_SPRAY {ip}")
        elif source == "fw" and f[4] in ("drop", "allow") and f[3].isdigit():
            if f[4] != "drop":
                continue
            src, port = f[2], int(f[3])
            dq = drops.setdefault(src, deque())
            cnt = ports.setdefault(src, Counter())
            dq.append((t, port))
            cnt[port] += 1
            while dq[0][0] < t - window:
                _, old = dq.popleft()
                cnt[old] -= 1
                if cnt[old] == 0:
                    del cnt[old]
            if len(cnt) >= scan_threshold and src not in scanned:
                scanned.add(src)
                out.append(f"{t} PORT_SCAN {src}")
    return out
