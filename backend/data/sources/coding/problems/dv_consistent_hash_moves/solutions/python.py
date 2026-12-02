import bisect


def _fnv1a(text):
    h = 0x811C9DC5
    for b in text.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def _ring(nodes, vnodes):
    points = sorted((_fnv1a(f"{n}#{i}"), f"{n}#{i}".encode("utf-8"), n) for n in nodes for i in range(vnodes))
    return [p[0] for p in points], [p[2] for p in points]


def _owner(ring, key):
    hashes, owners = ring
    i = bisect.bisect_left(hashes, _fnv1a(key))
    return owners[i % len(owners)]


def key_moves(before, after, vnodes, keys):
    r1, r2 = _ring(before, vnodes), _ring(after, vnodes)
    out = []
    for k in sorted(set(keys), key=lambda s: s.encode("utf-8")):
        a, b = _owner(r1, k), _owner(r2, k)
        if a != b:
            out.append(f"{k}: {a} -> {b}")
    out.append(f"moved {len(out)} of {len(set(keys))}")
    return out
