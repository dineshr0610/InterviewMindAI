import re

_PATTERNS = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")),
    ("CARD", re.compile(r"(?<![0-9])[0-9](?:[ -]?[0-9]){12,18}(?![0-9])")),
    ("IPV4", re.compile(r"(?<![0-9])(?<![0-9]\.)(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?!\.?[0-9])")),
    ("PHONE", re.compile(r"(?<![0-9+])(?:\+[0-9]{1,3}[ -]?)?(?:\([0-9]{3}\)|[0-9]{3})[ -]?[0-9]{3}[ -]?[0-9]{4}(?![0-9])")),
]


def _luhn(s):
    digits = [int(ch) for ch in s if ch.isdigit()]
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _valid(cat, s):
    if cat == "CARD":
        return _luhn(s)
    if cat == "IPV4":
        return all(int(part) <= 255 for part in s.split("."))
    return True


def mask_pii(text):
    spans = []
    for cat, pattern in _PATTERNS:
        for m in pattern.finditer(text):
            a, b = m.span()
            if _valid(cat, m.group()) and all(b <= s or a >= e for s, e, _, _ in spans):
                spans.append((a, b, cat, m.group()))
    spans.sort()
    numbers = {}
    counts = {"EMAIL": 0, "CARD": 0, "IPV4": 0, "PHONE": 0}
    out, pos = [], 0
    for a, b, cat, value in spans:
        key = (cat, value)
        if key not in numbers:
            numbers[key] = sum(1 for c, _ in numbers if c == cat) + 1
        counts[cat] += 1
        out.append(text[pos:a])
        out.append("[%s_%d]" % (cat, numbers[key]))
        pos = b
    out.append(text[pos:])
    return ["".join(out)] + ["%s=%d" % (c, counts[c]) for c in ("EMAIL", "CARD", "IPV4", "PHONE")]
