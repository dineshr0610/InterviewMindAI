def _split(origin):
    origin = origin.lower()
    scheme, _, rest = origin.partition("://")
    host, _, port = rest.partition(":")
    return scheme, host, port


def cors_decisions(origins, methods, headers, credentials, max_age, requests):
    allowed_headers = {h.lower() for h in headers} | {"accept", "accept-language", "content-language"}
    allowed_methods = set(methods) | {"GET", "HEAD", "POST"}
    out = []
    for method, origin, acr_method, acr_headers in requests:
        if not origin:
            out.append("none")
            continue
        specific = False
        star = False
        scheme, host, port = _split(origin)
        for entry in origins:
            if entry == "*":
                star = True
            elif "://*." in entry:
                es, eh, ep = _split(entry)
                domain = eh[1:]
                if es == scheme and ep == port and host.endswith(domain) and len(host) > len(domain):
                    specific = True
            elif entry.lower() == origin.lower():
                specific = True
        if not specific and not star:
            out.append("denied")
            continue
        allow = "*" if (not specific and not credentials) else origin
        tail = " credentials" if credentials else ""
        if method != "OPTIONS" or not acr_method:
            out.append("simple " + allow + tail)
            continue
        names = []
        for n in acr_headers.split(","):
            n = n.strip(" ").lower()
            if n and n not in names:
                names.append(n)
        if acr_method not in allowed_methods or any(n not in allowed_headers for n in names):
            out.append("denied")
            continue
        out.append("preflight %s %s %s %d%s" % (allow, acr_method, ",".join(names) or "-", max_age, tail))
    return out
