import re

TOKEN_RULES = [
    ("aws-access-key", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Za-z0-9])")),
    ("github-token", re.compile(r"(?<![A-Za-z0-9_])ghp_[A-Za-z0-9]{36}(?![A-Za-z0-9])")),
    ("private-key", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")),
]
ASSIGN = re.compile(r"\s*(?:export\s+)?([\"']?)([A-Za-z0-9_.-]+)\1\s*[:=]\s*(.*)")
URL = re.compile(r"[a-z][a-z0-9+.-]*://[^/\s:@]+:([^/\s@]+)@")
SENSITIVE = ("password", "passwd", "secret", "token", "api_key", "apikey", "private_key")


def unquote(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def placeholder(v):
    return (v == "" or v in ("null", "~") or (v.startswith("${") and v.endswith("}"))
            or (v.startswith("{{") and v.endswith("}}")) or (v.startswith("<") and v.endswith(">"))
            or set(v) == {"*"})


def scan_secrets(text):
    found = []
    for n, line in enumerate(text.split("\n"), 1):
        if "scan:ignore" in line:
            continue
        rules = set()
        for name, rx in TOKEN_RULES:
            if rx.search(line):
                rules.add(name)
        m = ASSIGN.fullmatch(line)
        if m and m.group(2).lower().endswith(SENSITIVE):
            if not placeholder(unquote(m.group(3).strip())):
                rules.add("credential-assignment")
        for um in URL.finditer(line):
            if not placeholder(um.group(1)):
                rules.add("url-credentials")
        found += [f"{n} {r}" for r in sorted(rules)]
    return found
