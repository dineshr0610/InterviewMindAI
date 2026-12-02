def _ip(s):
    parts = s.split(".")
    if len(parts) != 4 or not all(p.isdigit() and p.isascii() and int(p) <= 255 for p in parts):
        return None
    v = 0
    for p in parts:
        v = v * 256 + int(p)
    return v


def route_lookup(routes, destinations):
    table = []
    for order, line in enumerate(routes):
        tok = line.split()
        kind = "unicast"
        if tok and tok[0] in ("blackhole", "unreachable"):
            kind = tok.pop(0)
        if not tok:
            continue
        prefix = tok.pop(0)
        if prefix == "default":
            net, plen = 0, 0
        else:
            if "/" in prefix:
                addr, _, length = prefix.partition("/")
                if not length.isdigit() or int(length) > 32:
                    continue
                plen = int(length)
            else:
                addr, plen = prefix, 32
            net = _ip(addr)
            if net is None:
                continue
            mask = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF
            if net & ~mask & 0xFFFFFFFF:
                continue  # host bits set: rejected like `ip route` does
        opts = dict(zip(tok[0::2], tok[1::2]))
        metric = int(opts.get("metric", "0"))
        if kind == "unicast" and "via" not in opts and "dev" not in opts:
            continue
        table.append((plen, metric, order, net, kind, opts))
    out = []
    for d in destinations:
        ip = _ip(d)
        best = None
        for plen, metric, order, net, kind, opts in table:
            mask = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF
            if ip & mask == net:
                key = (-plen, metric, order)
                if best is None or key < best[0]:
                    best = (key, kind, opts)
        if best is None or best[1] == "unreachable":
            out.append(f"{d} unreachable")
        elif best[1] == "blackhole":
            out.append(f"{d} blackhole")
        else:
            opts = best[2]
            parts = [d]
            if "via" in opts:
                parts += ["via", opts["via"]]
            if "dev" in opts:
                parts += ["dev", opts["dev"]]
            out.append(" ".join(parts))
    return out
