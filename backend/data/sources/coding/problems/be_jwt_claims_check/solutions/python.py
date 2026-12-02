import json

_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
_VALUE = {ch: i for i, ch in enumerate(_ALPHABET)}
_ALGS = {"HS256", "RS256", "ES256"}


def _b64url(segment):
    if any(ch not in _VALUE for ch in segment) or len(segment) % 4 == 1:
        raise ValueError("bad base64url")
    out = bytearray()
    bits = nbits = 0
    for ch in segment:
        bits = (bits << 6) | _VALUE[ch]
        nbits += 6
        if nbits >= 8:
            nbits -= 8
            out.append((bits >> nbits) & 0xFF)
    return bytes(out)


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_token(token, now, issuer, audience, leeway):
    parts = token.split(".")
    if len(parts) != 3 or not parts[0] or not parts[1]:
        return "malformed"
    try:
        _b64url(parts[2])
        header = json.loads(_b64url(parts[0]).decode("utf-8"))
        payload = json.loads(_b64url(parts[1]).decode("utf-8"))
    except ValueError:
        return "malformed"
    if not isinstance(header, dict) or not isinstance(payload, dict):
        return "malformed"
    alg = header.get("alg")
    if not isinstance(alg, str) or alg not in _ALGS:
        return "unsupported_alg"
    exp = payload.get("exp")
    if not _is_number(exp):
        return "missing_exp"
    if now >= exp + leeway:
        return "expired"
    nbf = payload.get("nbf")
    if _is_number(nbf) and now + leeway < nbf:
        return "not_yet_valid"
    if payload.get("iss") != issuer:
        return "bad_issuer"
    aud = payload.get("aud")
    if not (aud == audience or (isinstance(aud, list) and audience in aud)):
        return "bad_audience"
    return "valid"
