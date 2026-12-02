import re

_DIGITS = re.compile(r"[0-9]+")


def expand_cron_field(field, min_value, max_value):
    values = set()
    for item in field.split(","):
        base, slash, step_text = item.partition("/")
        step = 1
        if slash:
            if not _DIGITS.fullmatch(step_text) or int(step_text) == 0:
                return []
            step = int(step_text)
        if base == "*":
            lo, hi = min_value, max_value
        else:
            a, dash, b = base.partition("-")
            if not _DIGITS.fullmatch(a) or (dash and not _DIGITS.fullmatch(b)):
                return []
            lo = int(a)
            hi = int(b) if dash else (max_value if slash else lo)
            if lo < min_value or hi > max_value or lo > hi:
                return []
        values.update(range(lo, hi + 1, step))
    return sorted(values)
