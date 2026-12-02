import bisect


def _parse(cidr):
    addr, length = cidr.split("/")
    v = 0
    for p in addr.split("."):
        v = v * 256 + int(p)
    return v, int(length)


def _fmt(v, length):
    return ".".join(str((v >> s) & 255) for s in (24, 16, 8, 0)) + f"/{length}"


def allocate_subnets(vpc, reserved, requests):
    base, vlen = _parse(vpc)
    vend = base + (1 << (32 - vlen))
    spans = sorted((s, s + (1 << (32 - l))) for s, l in map(_parse, reserved))
    used = []  # sorted, disjoint list of (start, end)
    for s, e in spans:
        if used and s <= used[-1][1]:
            used[-1] = (used[-1][0], max(used[-1][1], e))
        else:
            used.append((s, e))
    out = []
    for plen in requests:
        if plen < vlen or plen > 32:
            out.append("FAILED")
            continue
        size = 1 << (32 - plen)
        cand = base
        placed = None
        i = 0
        while cand + size <= vend:
            # skip blocks that end before the candidate starts
            i = bisect.bisect_right(used, (cand, 1 << 40)) - 1
            if i < 0:
                i = 0
            conflict = None
            j = max(0, i)
            while j < len(used) and used[j][0] < cand + size:
                if used[j][1] > cand:
                    conflict = used[j]
                    break
                j += 1
            if conflict is None:
                placed = cand
                break
            nxt = conflict[1]
            cand = (nxt + size - 1) // size * size
        if placed is None:
            out.append("FAILED")
        else:
            bisect.insort(used, (placed, placed + size))
            out.append(_fmt(placed, plen))
    return out
