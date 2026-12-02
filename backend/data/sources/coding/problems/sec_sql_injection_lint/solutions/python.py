import re

SQL_PATTERNS = [re.compile(p, re.IGNORECASE) for p in (
    r"\bselect\b.*\bfrom\b", r"\binsert\s+into\b", r"\bupdate\b.*\bset\b", r"\bdelete\s+from\b",
    r"\bwhere\b", r"\border\s+by\b")]
QUOTES = "'\"`"
PREFIX = "fFrRbBuU"


def _is_ident(ch):
    return ch.isascii() and (ch.isalnum() or ch == "_")


def _literal_start(line, q):
    for k in range(3):
        if q + k >= len(line):
            return False
        if line[q + k] in QUOTES:
            return True
        if line[q + k] not in PREFIX:
            return False
    return False


def _unsafe(line, start, end, prefix, quote, body):
    n = len(line)
    if "f" in prefix.lower() and "{" in body:
        return True
    if quote == "`" and "${" in body:
        return True
    p = end
    while p < n and line[p] == " ":
        p += 1
    if p < n and line[p] == "%":
        return True
    if line.startswith(".format(", p):
        return True
    if p < n and line[p] == "+":
        q = p + 1
        while q < n and line[q] == " ":
            q += 1
        if not _literal_start(line, q):
            return True
    p = start - 1
    while p >= 0 and line[p] == " ":
        p -= 1
    if p >= 0 and line[p] == "+":
        q = p - 1
        while q >= 0 and line[q] == " ":
            q -= 1
        if q < 0 or line[q] not in QUOTES:
            return True
    return False


def find_sqli_lines(lines):
    flagged = []
    for number, line in enumerate(lines, 1):
        head = line.lstrip()
        if head.startswith("#") or head.startswith("//"):
            continue
        n, i, hit = len(line), 0, False
        while i < n and not hit:
            if line[i] not in QUOTES:
                i += 1
                continue
            quote = line[i]
            k = i
            while k > 0 and i - k < 2 and line[k - 1] in PREFIX:
                k -= 1
            if k < i and k > 0 and _is_ident(line[k - 1]):
                k = i
            j = i + 1
            while j < n and line[j] != quote:
                j += 2 if line[j] == "\\" else 1
            body = line[i + 1:min(j, n)]
            end = min(j + 1, n)
            if any(p.search(body) for p in SQL_PATTERNS):
                hit = _unsafe(line, k, end, line[k:i], quote, body)
            i = end
        if hit:
            flagged.append(number)
    return flagged
