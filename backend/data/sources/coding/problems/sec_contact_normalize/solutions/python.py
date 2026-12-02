import re

_LOCAL = re.compile(r"[A-Za-z0-9._%+-]{1,64}")
_LABEL = re.compile(r"[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_TLD = re.compile(r"[A-Za-z]{2,63}")


def _email(value):
    if value.count("@") != 1:
        return None
    local, domain = value.split("@")
    if not _LOCAL.fullmatch(local) or local[0] == "." or local[-1] == "." or ".." in local:
        return None
    labels = domain.split(".")
    if len(labels) < 2 or any(not _LABEL.fullmatch(x) for x in labels) or not _TLD.fullmatch(labels[-1]):
        return None
    domain = domain.lower()
    if domain in ("gmail.com", "googlemail.com"):
        local = local.split("+", 1)[0].replace(".", "").lower()
        domain = "gmail.com"
        if not local:
            return None
    result = local + "@" + domain
    return result if len(result) <= 254 else None


def _phone(value, country_code):
    s = re.sub(r"[ .()-]", "", value)
    if s.startswith("00"):
        s = "+" + s[2:]
    if s.startswith("+"):
        digits = s[1:]
        if not re.fullmatch(r"[1-9][0-9]{7,14}", digits):
            return None
        return "+" + digits
    if not re.fullmatch(r"[0-9]+", s):
        return None
    if s.startswith("0"):
        s = s[1:]
    if not re.fullmatch(r"[1-9][0-9]{5,11}", s):
        return None
    full = country_code + s
    return "+" + full if 8 <= len(full) <= 15 else None


def normalize_contacts(entries, default_country_code):
    out = []
    for entry in entries:
        kind, _, value = entry.partition(":")
        value = value.strip(" \t")
        if kind == "email":
            result = _email(value)
        elif kind == "phone":
            result = _phone(value, default_country_code)
        else:
            result = None
        out.append(result or "INVALID")
    return out
