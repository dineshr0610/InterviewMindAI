import sys


def norm_name(name):
    first, sep, rest = name.partition("/")
    if sep and ("." in first or ":" in first or first == "localhost"):
        if first == "docker.io" and "/" not in rest:
            return "docker.io/library/" + rest
        return name
    return "docker.io/" + (name if sep else "library/" + name)


def normalize(ref):
    if "@" in ref:
        name, digest = ref.split("@", 1)
        slash = name.rfind("/")
        colon = name.rfind(":")
        if colon > slash:
            name = name[:colon]
        return norm_name(name) + "@" + digest
    slash = ref.rfind("/")
    colon = ref.rfind(":")
    if colon > slash:
        name, tag = ref[:colon], ref[colon + 1:]
    else:
        name, tag = ref, "latest"
    return norm_name(name) + ":" + tag


sections = {"current": {}, "desired": {}}
section = None
for line in sys.stdin.read().split("\n"):
    f = line.split()
    if len(f) == 1 and f[0] in ("[current]", "[desired]"):
        section = f[0][1:-1]
        continue
    if section is None or len(f) != 3:
        continue
    sections[section][f[0]] = (f[1], int(f[2]))

cur, des = sections["current"], sections["desired"]
added = changed = removed = 0
for svc in sorted(set(cur) | set(des), key=lambda s: s.encode()):
    if svc not in cur:
        added += 1
        print(f"+ {svc} {des[svc][0]} x{des[svc][1]}")
    elif svc not in des:
        removed += 1
        print(f"- {svc}")
    else:
        (ci, cr), (di, dr) = cur[svc], des[svc]
        diff = False
        if normalize(ci) != normalize(di):
            print(f"~ {svc} image {ci} -> {di}")
            diff = True
        if cr != dr:
            print(f"~ {svc} replicas {cr} -> {dr}")
            diff = True
        changed += diff
print(f"Summary: {added} added, {changed} changed, {removed} removed")
