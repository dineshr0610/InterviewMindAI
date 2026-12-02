import sys

lines = sys.stdin.read().split("\n")
users = []
groups = []
target = users
for line in lines:
    if line == "---":
        target = groups
        continue
    if not line.strip():
        continue
    target.append(line.split(":"))
users = [u for u in users if len(u) == 7 and u[2].isdigit() and u[3].isdigit()]
groups = [g for g in groups if len(g) == 4 and g[2].isdigit()]

user_names = {u[0] for u in users}
gids = {int(g[2]) for g in groups}
NOLOGIN = ("/usr/sbin/nologin", "/sbin/nologin", "/bin/false", "/usr/bin/false")
findings = []
for u in users:
    name, pw, uid, gid, shell = u[0], u[1], int(u[2]), int(u[3]), u[6]
    if uid == 0 and name != "root":
        findings.append((0, name.encode(), f"UID0 {name}"))
    if pw == "":
        findings.append((2, name.encode(), f"NOPASS {name}"))
    if gid not in gids:
        findings.append((3, name.encode(), f"BADGID {name} {gid}"))
    if 0 < uid < 1000 and shell not in NOLOGIN:
        findings.append((5, name.encode(), f"SHELL {name} {shell}"))
by_uid = {}
for u in users:
    by_uid.setdefault(int(u[2]), set()).add(u[0])
for uid, names in by_uid.items():
    if len(names) > 1:
        findings.append((1, uid, "DUPUID %d %s" % (uid, ",".join(sorted(names, key=str.encode)))))
for g in groups:
    for m in g[3].split(","):
        if m and m not in user_names:
            findings.append((4, (g[0].encode(), m.encode()), f"GHOST {g[0]} {m}"))
uniq = {}
for f in findings:
    uniq[f[2]] = f
out = sorted(uniq.values(), key=lambda f: (f[0], f[1] if f[0] == 1 else 0, f[2].encode()))
if not out:
    print("CLEAN")
for f in out:
    print(f[2])
