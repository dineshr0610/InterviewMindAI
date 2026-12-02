ARCHIVE_SUFFIXES = (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")


def _instructions(lines):
    out = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        start = i + 1
        parts = []
        text = lines[i]
        while True:
            t = text.rstrip()
            i += 1
            if not t.endswith("\\"):
                parts.append(t)
                break
            parts.append(t[:-1])
            while i < len(lines) and lines[i].strip().startswith("#"):
                i += 1
            if i >= len(lines):
                break
            text = lines[i]
        full = " ".join(" ".join(parts).split())
        keyword, _, args = full.partition(" ")
        out.append((start, keyword.upper(), args))
    return out


def _has_yes_flag(tokens):
    for t in tokens:
        if t in ("--yes", "--assume-yes"):
            return True
        if t.startswith("-") and not t.startswith("--") and "y" in t[1:]:
            return True
    return False


def lint_dockerfile(lines):
    findings = []
    aliases = set()
    last_from = user_line = user_name = None
    for line_no, keyword, args in _instructions(lines):
        tokens = args.split()
        if keyword == "FROM":
            rest = [t for t in tokens if not t.startswith("--")]
            image = rest[0] if rest else ""
            if image.lower() not in aliases and image != "scratch" and "@" not in image:
                slash, colon = image.rfind("/"), image.rfind(":")
                tag = image[colon + 1:] if colon > slash else None
                if tag is None or tag == "latest":
                    findings.append((line_no, "DL001"))
            if len(rest) >= 3 and rest[1].lower() == "as":
                aliases.add(rest[2].lower())
            last_from, user_line, user_name = line_no, None, None
        elif keyword == "RUN" and "apt-get install" in args:
            if not _has_yes_flag(tokens):
                findings.append((line_no, "DL002"))
            if "rm -rf /var/lib/apt/lists" not in args:
                findings.append((line_no, "DL003"))
        elif keyword == "ADD":
            rest = [t for t in tokens if not t.startswith("--")]
            for src in rest[:-1]:
                if not (src.startswith(("http://", "https://")) or src.endswith(ARCHIVE_SUFFIXES)):
                    findings.append((line_no, "DL004"))
                    break
        elif keyword == "USER":
            user_line, user_name = line_no, (tokens[0].split(":")[0] if tokens else "")
        elif keyword == "MAINTAINER":
            findings.append((line_no, "DL006"))
    if last_from is not None:
        if user_line is None:
            findings.append((last_from, "DL005"))
        elif user_name in ("root", "0"):
            findings.append((user_line, "DL005"))
    findings.sort()
    return ["%d:%s" % f for f in findings]
