import re

HEADER = re.compile(r"([a-z]+)(\([^()]+\))?(!)?: .+")


def next_version(last_stable, last_prerelease, commits, channel):
    level = 0  # 0 none, 1 patch, 2 minor, 3 major
    for message in commits:
        lines = message.split("\n")
        m = HEADER.fullmatch(lines[0])
        if not m:
            continue
        breaking = bool(m.group(3)) or any(l.startswith(("BREAKING CHANGE: ", "BREAKING-CHANGE: ")) for l in lines[1:])
        if breaking:
            level = max(level, 3)
        elif m.group(1) == "feat":
            level = max(level, 2)
        elif m.group(1) in ("fix", "perf"):
            level = max(level, 1)
    if level == 0:
        return "no release"
    major, minor, patch = (int(x) for x in last_stable.lstrip("v").split("."))
    if level == 3 and major == 0:
        level = 2
    if level == 3:
        base = f"{major + 1}.0.0"
    elif level == 2:
        base = f"{major}.{minor + 1}.0"
    else:
        base = f"{major}.{minor}.{patch + 1}"
    if channel == "":
        return base
    pre = last_prerelease.lstrip("v")
    if pre.startswith(base + "-" + channel + "."):
        n = int(pre[len(base) + len(channel) + 2:])
        return f"{base}-{channel}.{n + 1}"
    return f"{base}-{channel}.1"
