import re


def _glob(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out)


def _matches(pattern, path):
    pattern = pattern.strip("/")
    if pattern.startswith("./"):
        pattern = pattern[2:]
    if pattern in ("", "."):
        return True
    rx = _glob(pattern)
    parts = path.split("/")
    return any(rx.fullmatch("/".join(parts[:k])) for k in range(1, len(parts) + 1))


def first_cache_miss(instructions, changed_files, changed_args, dockerignore):
    rules = []
    for line in dockerignore:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        rules.append((line.startswith("!"), line.lstrip("!")))

    def ignored(path):
        state = False
        for negate, pat in rules:
            if _matches(pat, path):
                state = not negate
        return state

    context = [f for f in changed_files if not ignored(f)]
    declared = set()
    changed = set(changed_args)
    for idx, ins in enumerate(instructions, 1):
        parts = ins.split()
        kw = parts[0].upper()
        args = parts[1:]
        live = declared & changed
        if live and kw == "RUN":
            return idx
        for name in live:
            if re.search(r"\$(\{" + re.escape(name) + r"\}|" + re.escape(name) + r"(?![A-Za-z0-9_]))", ins):
                return idx
        if kw in ("COPY", "ADD"):
            srcs = [a for a in args if not a.startswith("--")][:-1]
            for s in srcs:
                if s.startswith(("http://", "https://")):
                    continue
                if any(_matches(s, f) for f in context):
                    return idx
        if kw == "ARG":
            declared.add(args[0].split("=", 1)[0])
    return 0
