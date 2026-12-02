import re

_OCTET = re.compile(r"0|[1-9][0-9]{0,2}")
_PREFIX = re.compile(r"0|[1-9][0-9]?")


def _parse(cidr):
    addr, slash, prefix = cidr.partition("/")
    if slash:
        if not _PREFIX.fullmatch(prefix) or int(prefix) > 32:
            return None
        length = int(prefix)
    else:
        length = 32
    parts = addr.split(".")
    if len(parts) != 4 or any(not _OCTET.fullmatch(p) or int(p) > 255 for p in parts):
        return None
    ip = 0
    for p in parts:
        ip = ip * 256 + int(p)
    mask = ((1 << length) - 1) << (32 - length)
    if ip & ~mask & 0xFFFFFFFF:
        return None                      # host bits set: not a network address
    return ip, length


def cidr_relations(pairs):
    out = []
    for a, b in pairs:
        pa, pb = _parse(a), _parse(b)
        if pa is None or pb is None:
            out.append("invalid")
            continue
        (ia, la), (ib, lb) = pa, pb
        shorter = min(la, lb)
        mask = ((1 << shorter) - 1) << (32 - shorter)
        if (ia & mask) != (ib & mask):
            out.append("disjoint")
        elif la == lb:
            out.append("equal")
        else:
            out.append("a_contains_b" if la < lb else "b_contains_a")
    return out
