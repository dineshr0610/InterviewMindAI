_NUMERIC = ("max-age", "s-maxage", "stale-while-revalidate")


def cache_decisions(cases):
    out = []
    for header, age, authorized, elapsed in cases:
        d = {}
        for item in header.split(","):
            item = item.strip(" ")
            if not item:
                continue
            name, eq, value = item.partition("=")
            name = name.strip(" ").lower()
            value = value.strip(" ")
            if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
                value = value[1:-1]
            if name in _NUMERIC:
                if not (value.isdigit() and value.isascii()):
                    continue
                value = int(value)
            if name not in d:
                d[name] = value
        if "no-store" in d or "private" in d:
            out.append("bypass")
            continue
        if authorized == "yes" and not any(x in d for x in ("public", "s-maxage", "must-revalidate")):
            out.append("bypass")
            continue
        lifetime = d.get("s-maxage", d.get("max-age", 0))
        if "no-cache" in d or lifetime == 0:
            out.append("revalidate")
            continue
        current = int(age or "0") + int(elapsed)
        if current < lifetime:
            out.append("fresh %d" % (lifetime - current))
        elif "must-revalidate" in d or "proxy-revalidate" in d:
            out.append("revalidate")
        elif "stale-while-revalidate" in d and current < lifetime + d["stale-while-revalidate"]:
            out.append("stale-while-revalidate")
        else:
            out.append("revalidate")
    return out
