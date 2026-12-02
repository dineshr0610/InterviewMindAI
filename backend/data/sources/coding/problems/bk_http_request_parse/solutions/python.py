import re

_LINE = re.compile(r"^([A-Z]+) (\S+) (HTTP/[0-9]\.[0-9])$")
_NAME = re.compile(r"^[A-Za-z0-9!#$%&'*+\-.^_`|~]+$")


def parse_request(raw):
    head, sep, body = raw.partition("\r\n\r\n")
    if not sep:
        return ["400 incomplete head"]
    lines = head.split("\r\n")
    m = _LINE.match(lines[0])
    if not m or not (m.group(2).startswith("/") or (m.group(2) == "*" and m.group(1) == "OPTIONS")):
        return ["400 bad request line"]
    method, target, version = m.groups()
    if version not in ("HTTP/1.0", "HTTP/1.1"):
        return ["505 version not supported"]
    headers = {}
    for line in lines[1:]:
        name, colon, value = line.partition(":")
        if not colon or not _NAME.match(name):
            return ["400 bad header"]
        headers.setdefault(name.lower(), []).append(value.strip(" \t"))
    if "transfer-encoding" in headers:
        return ["501 not implemented"]
    hosts = headers.get("host", [])
    if len(hosts) > 1:
        return ["400 duplicate host"]
    if version == "HTTP/1.1" and not hosts:
        return ["400 missing host"]
    if "content-length" in headers:
        cl = headers["content-length"]
        if any(not (v.isdigit() and v.isascii()) for v in cl) or len(set(cl)) > 1:
            return ["400 bad content-length"]
        n = int(cl[0])
        if len(body) < n:
            return ["400 incomplete body"]
        if len(body) > n:
            return ["400 unexpected data"]
        headers["content-length"] = [cl[0]]
    elif body:
        return ["400 unexpected data"]
    out = ["%s %s %s" % (method, target, version)]
    for name in sorted(headers):
        out.append("%s: %s" % (name, ", ".join(headers[name])))
    out.append("body: %d" % len(body))
    return out
