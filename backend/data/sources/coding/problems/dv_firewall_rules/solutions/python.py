def _ip(s):
    v = 0
    for p in s.split("."):
        v = v * 256 + int(p)
    return v


def _in_cidr(ip, spec):
    neg = spec.startswith("!")
    spec = spec.lstrip("!")
    net, _, length = spec.partition("/")
    plen = int(length) if length else 32
    mask = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF
    hit = (ip & mask) == (_ip(net) & mask)
    return hit != neg


def evaluate_firewall(policy, rules, packets):
    parsed = []
    for r in rules:
        tok = r.split()
        parsed.append((tok[0], dict(zip(tok[1::2], tok[2::2]))))
    out = []
    for pkt in packets:
        p = pkt.split()
        proto, src, dst, state = p[0], p[1], p[3], p[4]
        sport = dport = None
        if ":" in src:
            src, sport = src.split(":")
        if ":" in dst:
            dst, dport = dst.split(":")
        sip, dip = _ip(src), _ip(dst)
        logged = []
        verdict = None
        for n, (action, o) in enumerate(parsed, 1):
            if o.get("proto", "all") not in ("all", proto):
                continue
            if "src" in o and not _in_cidr(sip, o["src"]):
                continue
            if "dst" in o and not _in_cidr(dip, o["dst"]):
                continue
            if "dport" in o:
                if dport is None:
                    continue
                lo, _, hi = o["dport"].partition(":")
                if not int(lo) <= int(dport) <= int(hi or lo):
                    continue
            if "state" in o and state not in o["state"].split(","):
                continue
            if action == "LOG":
                logged.append(str(n))
                continue
            verdict = f"{action} by rule {n}"
            break
        if verdict is None:
            verdict = f"{policy} by policy"
        if logged:
            verdict += " (logged by " + ",".join(logged) + ")"
        out.append(verdict)
    return out
