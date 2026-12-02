import re


def _glob(pattern, text, ignore_case):
    rx = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(rx, text, re.IGNORECASE | re.DOTALL if ignore_case else re.DOTALL) is not None


def _as_list(v):
    return v if isinstance(v, list) else [v]


def _ip_in(ip, cidr):
    def num(a):
        n = 0
        for p in a.split("."):
            n = n * 256 + int(p)
        return n
    net, _, length = cidr.partition("/")
    plen = int(length) if length else 32
    mask = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF
    return num(ip) & mask == num(net) & mask


POSITIVE = {
    "StringEquals": lambda have, want: have == want,
    "StringLike": lambda have, want: _glob(want, have, False),
    "IpAddress": lambda have, want: _ip_in(have, want),
    "Bool": lambda have, want: have.lower() == want.lower(),
    "NumericLessThan": lambda have, want: float(have) < float(want),
    "NumericGreaterThanEquals": lambda have, want: float(have) >= float(want),
}
NEGATED = {"StringNotEquals": "StringEquals", "StringNotLike": "StringLike", "NotIpAddress": "IpAddress"}


def _conditions_hold(cond, ctx):
    for op, block in (cond or {}).items():
        for key, wanted in block.items():
            wanted = _as_list(wanted)
            if op in NEGATED:
                if key not in ctx:
                    continue
                if any(POSITIVE[NEGATED[op]](ctx[key], w) for w in wanted):
                    return False
            else:
                if key not in ctx or not any(POSITIVE[op](ctx[key], w) for w in wanted):
                    return False
    return True


def _matches(st, req):
    if "Action" in st:
        if not any(_glob(a, req["action"], True) for a in _as_list(st["Action"])):
            return False
    elif any(_glob(a, req["action"], True) for a in _as_list(st["NotAction"])):
        return False
    if "Resource" in st:
        if not any(_glob(r, req["resource"], False) for r in _as_list(st["Resource"])):
            return False
    elif any(_glob(r, req["resource"], False) for r in _as_list(st["NotResource"])):
        return False
    return _conditions_hold(st.get("Condition"), req.get("context", {}))


def _any(policies, effect, req):
    return any(st["Effect"] == effect and _matches(st, req) for p in policies for st in p["Statement"])


def evaluate_iam(identity, boundary, scps, requests):
    out = []
    bnd = [boundary] if boundary else []
    for req in requests:
        if _any(identity + bnd + scps, "Deny", req):
            out.append("DENY explicit")
        elif scps and not _any(scps, "Allow", req):
            out.append("DENY scp")
        elif bnd and not _any(bnd, "Allow", req):
            out.append("DENY boundary")
        elif _any(identity, "Allow", req):
            out.append("ALLOW")
        else:
            out.append("DENY implicit")
    return out
