import base64
import hashlib
import hmac
import re

_B64 = re.compile(r"^[A-Za-z0-9_-]+$")
_HEX = re.compile(r"^[0-9a-f]{64}$")


def _sig(secret, msg):
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def token_ops(keys, skew, ops):
    table = {}
    for k in keys:
        kid, _, secret = k.partition(":")
        table[kid] = secret
    first_kid, first_secret = keys[0].split(":", 1)
    out = []
    for op in ops:
        parts = op.split(" ")
        if parts[0] == "sign":
            sub, now, ttl = parts[1], int(parts[2]), int(parts[3])
            claims = "%s|%d|%d" % (sub, now, now + ttl)
            payload = base64.urlsafe_b64encode(claims.encode()).rstrip(b"=").decode()
            out.append("%s.%s.%s" % (first_kid, payload, _sig(first_secret, first_kid + "." + payload)))
            continue
        token, now = parts[1], int(parts[2])
        segs = token.split(".")
        if len(segs) != 3 or not segs[0] or not _B64.match(segs[1]) or len(segs[1]) % 4 == 1 or not _HEX.match(segs[2]):
            out.append("malformed")
            continue
        kid, payload, sig = segs
        if kid not in table:
            out.append("unknown key")
            continue
        if not hmac.compare_digest(_sig(table[kid], kid + "." + payload), sig):
            out.append("bad signature")
            continue
        try:
            text = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)).decode("utf-8")
        except ValueError:
            out.append("malformed")
            continue
        f = text.split("|")
        if len(f) != 3 or not f[0] or not all(x.isdigit() and x.isascii() for x in f[1:]):
            out.append("malformed")
            continue
        iat, exp = int(f[1]), int(f[2])
        if now >= exp + skew:
            out.append("expired")
        elif iat > now + skew:
            out.append("not yet valid")
        else:
            out.append("valid " + f[0])
    return out
